// DBZScouterHUD: the console from raw_sprites/user/hud.png (cut by tools/gen_hudart.py).
//   bottom console: Dragon Radar (live blips), KI readout + bar, animated pilot portrait (helmet in Act 1),
//                   power level, dash meter, health, armour, ammo (magazine / reserve) + lit ammo type
//   top-left : stage + score          top-right: scouter target power + threat
//   centre   : flashing [! BEAM CHARGE !]          top-centre: boss health bar
// All positions are in the mock-up's 1344x756 pixel space, scaled to the screen width.

class DBZScouterHUD : BaseStatusBar
{
	HUDFont fnt, small;
	int lastHealth, faceTimer;
	String faceState;		// C centre, L/R look, G grit, S smirk, O ouch, D dead
	int lastAmmo;
	double shownBoss;

	override void Init()
	{
		Super.Init();
		SetSize(0, 320, 200);
		fnt = HUDFont.Create(BigFont);
		small = HUDFont.Create(SmallFont);
		faceState = "C";
	}

	override void Tick()
	{
		Super.Tick();
		let mo = CPlayer.mo;
		if (!mo) return;
		int hp = mo.health;
		if (faceTimer > 0) faceTimer--;
		if (hp <= 0) { faceState = "D"; lastHealth = hp; return; }

		if (hp < lastHealth)
		{
			faceTimer = 20;
			faceState = "O";
			let att = CPlayer.attacker;
			if (att && att != mo && lastHealth - hp < 20)
			{
				double d = Actor.DeltaAngle(mo.angle, mo.AngleTo(att));
				if (d > 30) faceState = "L"; else if (d < -30) faceState = "R";
			}
		}
		else if (CPlayer.bonuscount > 0 && faceTimer <= 0)
		{
			faceState = "S"; faceTimer = 30;
		}
		else if (faceTimer <= 0)
		{
			faceState = (CPlayer.cmd.buttons & BT_ATTACK) ? "G" : "C";
			if (faceState == "C" && (level.time / 70) % 3 == 1) faceState = ((level.time / 70) % 2) ? "L" : "R";	// idle glance
		}
		lastHealth = hp;
		let p = DBZPlayer(mo);
		double target = (p && p.bossTarget && p.bossTarget.health > 0) ? double(p.bossTarget.health) / p.bossTarget.SpawnHealth() : 0;
		shownBoss += (target - shownBoss) * 0.15;
		if (level.time % 4 == 0) ScanRadar(mo);
	}

	// ---- Dragon Radar contacts, refreshed every 4 tics
	Array<double> blipX, blipY;
	Array<int> blipKind;		// 0 enemy, 1 ally, 2 boss
	const RADAR_RANGE = 1600.0;

	void ScanRadar(Actor mo)
	{
		blipX.Clear(); blipY.Clear(); blipKind.Clear();
		let it = ThinkerIterator.Create("DBZEnemy");
		DBZEnemy e;
		while (e = DBZEnemy(it.Next()))
		{
			if (e.health <= 0) continue;
			Vector2 d = mo.Vec2To(e);
			double dist = d.Length();
			if (dist > RADAR_RANGE) continue;
			double rel = VectorAngle(d.x, d.y) - mo.angle;
			double f = dist / RADAR_RANGE;
			blipX.Push(-sin(rel) * f);
			blipY.Push(-cos(rel) * f);
			blipKind.Push(e is "DBZBoss" || e.threat >= 5 ? 2 : (e.bFRIENDLY ? 1 : 0));
		}
	}

	// ---- drawing helpers in mock-up pixel space
	double k; int SW, SH;
	double X(double x) { return x * k; }
	double YB(double y) { return SH - (756 - y) * k; }		// bottom console rows
	double YT(double y) { return y * k; }				// top readouts

	void Rect(double x0, double y0, double x1, double y1, Color c, double alpha = 1.0)
	{
		int ix0 = int(x0), iy0 = int(y0), ix1 = max(int(x1), ix0 + 1), iy1 = max(int(y1), iy0 + 1);
		if (alpha >= 1.0) Screen.Clear(ix0, iy0, ix1, iy1, c);
		else Screen.Dim(c, alpha, ix0, iy0, ix1 - ix0, iy1 - iy0);
	}

	// text whose cap height is h mock-up pixels; align 0 left, 1 centre, 2 right
	void Txt(Font f, String s, double x, double y, double h, int col, int align = 0)
	{
		double sc = h * k / f.GetHeight();
		double w = f.StringWidth(s) * sc;
		if (align == 2) x -= w; else if (align == 1) x -= w / 2;
		Screen.DrawText(f, col, x, y, s, DTA_ScaleX, sc, DTA_ScaleY, sc);
	}

	void Pic(String name, double x0, double y0, double x1, double y1)
	{
		TextureID t = TexMan.CheckForTexture(name, TexMan.Type_Any);
		if (!t.IsValid()) return;
		Screen.DrawTexture(t, false, x0, y0, DTA_DestWidthF, x1 - x0, DTA_DestHeightF, y1 - y0,
			DTA_TopOffset, 0, DTA_LeftOffset, 0);
	}

	override void Draw(int state, double TicFrac)
	{
		Super.Draw(state, TicFrac);
		lastState = state;		// actual drawing happens in DrawScouter(), called from RenderOverlay
	}
	int lastState;

	void DrawScouter()
	{
		if (lastState == HUD_None || lastState == HUD_AltHud || automapactive) return;
		SH = Screen.GetHeight(); SW = Screen.GetWidth(); k = SW / 1344.0;
		let mo = CPlayer.mo;
		let p = DBZPlayer(mo);
		if (!mo) return;
		bool fullHud = lastState == HUD_StatusBar || lastState == HUD_Fullscreen;

		// ================= bottom console
		Pic("HUDBAR", 0, YB(580), SW, SH);

		// Dragon Radar: sweep line + live contacts (red enemy, yellow ally, big orange boss)
		double rcx = X(101), rcy = YB(657), rr = 52 * k;
		double sweep = level.time * 6.0;
		for (int i = 1; i < 12; i++)
			Rect(rcx + cos(sweep) * rr * i / 12 - k, rcy - sin(sweep) * rr * i / 12 - k,
				rcx + cos(sweep) * rr * i / 12 + k, rcy - sin(sweep) * rr * i / 12 + k, Color(120, 255, 120), 0.7);
		for (int i = 0; i < blipX.Size(); i++)
		{
			double bx = rcx + blipX[i] * rr, by = rcy + blipY[i] * rr;
			double bs = (blipKind[i] == 2 ? 4.5 : 3) * k;
			Color bc = blipKind[i] == 1 ? Color(255, 230, 60) : (blipKind[i] == 2 ? Color(255, 140, 20) : Color(255, 40, 30));
			Rect(bx - bs, by - bs, bx + bs, by + bs, bc);
		}
		Rect(rcx - 2 * k, rcy - 2 * k, rcx + 2 * k, rcy + 2 * k, Color(255, 255, 255));

		// KI
		double ki = p ? p.ki : 0;
		Txt(NewConsoleFont, String.Format("%d%%", int(ki)), X(400), YB(642), 36, Font.CR_CYAN, 2);
		double kf = ki / DBZPlayer.KI_MAX;
		Rect(X(234), YB(703), X(401), YB(729), Color(10, 30, 50));
		Rect(X(236), YB(706), X(236 + 163 * kf), YB(726), Color(80, 220, 255));
		for (int i = 0; i < 8; i++)		// lightning shimmer on the bar
		{
			double lx = X(240 + ((level.time * 7 + i * 23) % 150) * kf);
			Rect(lx, YB(708 + (i * 7 + level.time) % 14), lx + 3 * k, YB(710 + (i * 7 + level.time) % 14), Color(230, 255, 255));
		}

		// portrait: expression by state while healthy, then bloodied / beaten / dead tiers
		String face = "PFP1";
		if (faceState == "D" || mo.health <= 0) face = "PFP8";
		else if (mo.health < 25) face = "PFP7";
		else if (mo.health < 50) face = (faceState == "O") ? "PFP5" : "PFP6";
		else if (faceState == "L") face = "PFP2";
		else if (faceState == "R") face = "PFP3";
		else if (faceState == "G" || faceState == "S") face = "PFP4";
		else if (faceState == "O") face = "PFP5";
		Rect(X(452), YB(613), X(580), YB(742), Color(18, 34, 40));
		Pic(face, X(449), YB(610), X(583), YB(745));

		// power level + dash meter (the RAGE slot)
		int arm = GetArmorAmount();
		int pl = mo.health * 53 + arm * 11 + int(ki) * 7 + CPlayer.killcount * 25;
		Txt(NewConsoleFont, FormatThousands(pl), X(780), YB(656), 40, Font.CR_GREEN, 2);
		bool dashOk = p && p.dashCooldown <= 0 && p.ki >= DBZPlayer.DASH_COST;
		Txt(NewSmallFont, "DASH", X(613), YB(719), 15, dashOk ? Font.CR_CYAN : Font.CR_DARKGRAY);
		double df = p ? (p.dashCooldown > 0 ? 1.0 - p.dashCooldown / 22.0 : min(1.0, p.ki / DBZPlayer.DASH_COST)) : 0;
		Rect(X(668), YB(724), X(668 + 125 * df), YB(733), dashOk ? Color(80, 230, 255) : Color(230, 90, 40));

		// health / armour
		Txt(NewConsoleFont, String.Format("%d%%", mo.health), X(1000), YB(642), 30, mo.health < 25 ? Font.CR_RED : Font.CR_ORANGE, 2);
		Txt(NewConsoleFont, String.Format("%d%%", arm), X(1000), YB(709), 30, Font.CR_GOLD, 2);

		// ammo: magazine / reserve, and light the matching ammo-type button
		let w = CPlayer.ReadyWeapon;
		if (w)
		{
			let dw = DBZWeapon(w);
			String am;
			if (w is "DBZKiTorch") am = String.Format("KI %d%%", int(ki));
			else if (w is "DBZGauntlet") am = "KI FIST";
			else if (!w.Ammo1) am = dw && dw.magSize > 0 ? String.Format("%d / INF", dw.mag) : "INF";
			else if (dw && dw.magSize > 0) am = String.Format("%d / %d", dw.mag, w.Ammo1.Amount);
			else am = String.Format("%d", w.Ammo1.Amount);
			Txt(NewSmallFont, "AMMO:", X(1068), YB(622), 23, Font.CR_GOLD);
			bool low = dw && dw.magSize > 0 && dw.mag <= max(1, dw.magSize / 5);
			Txt(NewSmallFont, am, X(1236), YB(622), 23, low ? Font.CR_RED : Font.CR_GREEN, 2);
			int slot = 3;		// 0 bullets, 1 plasma, 2 rockets, 3 ki blasts
			if (w.Ammo1 is "PulseCell" || w.Ammo1 is "DodonShell") slot = 0;
			else if (w.Ammo1 is "GalickCore") slot = 1;
			else if (w.Ammo1 is "SpiritCore") slot = 2;
			double bx0 = slot % 2 ? 1197 : 1065, by0 = slot < 2 ? 659 : 702;
			Rect(X(bx0), YB(by0), X(bx0 + 125), YB(by0 + 34), Color(255, 210, 60), 0.28);
			Rect(X(bx0), YB(by0), X(bx0 + 125), YB(by0) + max(1, k * 2), Color(255, 220, 90));
			Rect(X(bx0), YB(by0 + 34) - max(1, k * 2), X(bx0 + 125), YB(by0 + 34), Color(255, 220, 90));
		}

		if (!p) return;

		// ================= top-left: stage + score
		Pic("HUDTL", X(52), YT(50), X(326), YT(128));
		String mapname = level.LevelName;
		if (mapname.Length() > 22) mapname = mapname.Left(22);
		Txt(NewSmallFont, String.Format("STAGE %02d: %s", level.levelnum, mapname.MakeUpper()), X(70), YT(64), 20, Font.CR_GREEN);
		int score = CPlayer.killcount * 100 + CPlayer.itemcount * 250 + CPlayer.secretcount * 1000;
		Txt(NewSmallFont, String.Format("SCORE: %07d", score), X(70), YT(90), 20, Font.CR_GREEN);
		let story = DBZStoryHandler(EventHandler.Find("DBZStoryHandler"));
		if (story && story.objective.Length())
			Txt(NewSmallFont, "> " .. story.objective.MakeUpper(), X(70), YT(110), 14, Font.CR_GOLD);

		// ================= top-right: scouter target
		Pic("HUDTR", X(1019), YT(48), X(1293), YT(128));
		let t = p.scoutTarget;
		if (t && t.health > 0)
		{
			let e = DBZEnemy(t);
			int threat = e ? e.threat : 1;
			int tpl = t.SpawnHealth() * max(threat, 1) * 37 + (level.time % 7) * 3;	// jitters like a real scouter
			String tn = t.GetTag().MakeUpper();
			if (tn.Length() > 26) tn = tn.Left(26);
			Txt(NewSmallFont, tn, X(1275), YT(60), 15, t.bFRIENDLY ? Font.CR_CYAN : Font.CR_GREEN, 2);
			Txt(NewSmallFont, String.Format("TARGET POWER: %d", tpl), X(1275), YT(76), 18, Font.CR_GREEN, 2);
			String tl = t.bFRIENDLY ? "ALLY" : threat >= 7 ? "EXTREME" : threat >= 4 ? "HIGH" : threat >= 2 ? "MEDIUM" : "LOW";
			Txt(NewSmallFont, "THREAT: " .. tl, X(1275), YT(96), 18, t.bFRIENDLY ? Font.CR_CYAN : (threat >= 4 ? Font.CR_RED : Font.CR_YELLOW), 2);
		}
		else if ((level.time / 18) % 2 == 0)
			Txt(NewSmallFont, "SCANNING...", X(1275), YT(80), 15, Font.CR_DARKGREEN, 2);

		// ================= beam warning
		if (p.beamWarnUntil > level.time && (level.time / 4) % 2 == 0)
			Txt(NewConsoleFont, "[! BEAM CHARGE !]", SW / 2, YT(170), 34, Font.CR_RED, 1);

		// ================= boss bar
		let b = p.bossTarget;
		if (b && b.health > 0)
		{
			double cx = SW / 2;
			Rect(cx - X(304), YT(18), cx + X(304), YT(46), Color(0, 0, 0), 0.75);
			Rect(cx - X(300), YT(22), cx + X(300), YT(42), Color(120, 0, 20));
			if (shownBoss > 0.002) Rect(cx - X(300), YT(22), cx - X(300) + X(600) * shownBoss, YT(42), Color(255, 40, 60));
			Rect(cx - X(300), YT(22), cx - X(300) + X(600) * double(b.health) / b.SpawnHealth(), YT(27), Color(255, 210, 60));
			Txt(NewSmallFont, b.GetTag().MakeUpper(), cx, YT(50), 16, Font.CR_GOLD, 1);
		}
	}

	static String FormatThousands(int n)
	{
		String s = String.Format("%d", n), res = "";
		int c = 0;
		for (int i = s.Length() - 1; i >= 0; i--)
		{
			res = s.Mid(i, 1) .. res;
			if (++c % 3 == 0 && i > 0) res = "," .. res;
		}
		return res;
	}
}

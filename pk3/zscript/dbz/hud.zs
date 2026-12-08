// DBZScouterHUD: green-glass scouter readout.
//   bottom-left : animated pilot portrait (helmet in Act 1, bare-headed from MAP05), cracks at low HP
//   bottom      : segmented HP / armour / ki gauges, dash + jab readiness
//   bottom-right: weapon name + ammo
//   centre-right: scouter lock-on (name, threat, power level)
//   centre      : flashing [! BEAM CHARGE !] when anything is charging a beam at you
//   top         : boss health bar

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
	}

	// ---- pixel-exact drawing helpers: (x, y) in 320x200-style units from an anchor, scaled by screen height
	const LT = 0; const CT = 1; const RT = 2; const LB = 4; const RB = 6;
	double sc; int SW, SH;

	Vector2 P(double x, double y, int an)
	{
		int ah = an & 3;
		double bx = ah == 0 ? 0 : ah == 1 ? SW / 2.0 : SW;
		double by = (an & 4) ? SH : 0;
		return (bx + x * sc, by + y * sc);
	}

	void Box(double x, double y, double w, double h, Color c, int an, double alpha = 1.0)
	{
		Vector2 p = P(x, y, an);
		int x0 = int(p.x), y0 = int(p.y), x1 = int(p.x + w * sc), y1 = int(p.y + h * sc);
		if (x1 <= x0) x1 = x0 + 1;
		if (y1 <= y0) y1 = y0 + 1;
		if (alpha >= 1.0) Screen.Clear(x0, y0, x1, y1, c);
		else Screen.Dim(c, alpha, x0, y0, x1 - x0, y1 - y0);
	}

	void Txt(Font f, String s, double x, double y, int an, int col, double k = 0.6, int align = 0)
	{
		double ts = sc * k;
		Vector2 p = P(x, y, an);
		double w = f.StringWidth(s) * ts;
		if (align == 2) p.x -= w; else if (align == 1) p.x -= w / 2;
		Screen.DrawText(f, col, p.x, p.y, s, DTA_ScaleX, ts, DTA_ScaleY, ts);
	}

	void Img(String name, double x, double y, int an, double size)
	{
		TextureID t = TexMan.CheckForTexture(name, TexMan.Type_Any);
		if (!t.IsValid()) return;
		Vector2 p = P(x, y, an);
		Screen.DrawTexture(t, false, p.x, p.y, DTA_DestWidthF, size * sc, DTA_DestHeightF, size * sc, DTA_TopOffset, 0, DTA_LeftOffset, 0);
	}

	void Gauge(double x, double y, int segs, double frac, Color on, Color off, String label)
	{
		Txt(SmallFont, label, x - 2, y - 1, LB, Font.CR_GREEN, 0.5, 2);
		int lit = int(ceil(clamp(frac, 0, 1) * segs - 0.001));
		for (int i = 0; i < segs; i++)
			Box(x + i * 5, y, 4, 4, i < lit ? on : off, LB);
	}

	int lastState;
	override void Draw(int state, double TicFrac)
	{
		Super.Draw(state, TicFrac);
		lastState = state;		// actual drawing happens in DrawScouter(), called from RenderOverlay
	}

	void DrawScouter()
	{
		if (lastState == HUD_None || lastState == HUD_AltHud || automapactive) return;
		SH = Screen.GetHeight(); SW = Screen.GetWidth(); sc = SH / 200.0;
		let mo = CPlayer.mo;
		let p = DBZPlayer(mo);
		if (!mo) return;

		// ---- scouter glass tint on the right edge
		Box(-40, 0, 40, 200, Color(40, 255, 120), RT, 0.10);

		// ---- portrait
		Box(4, -50, 46, 46, Color(0, 20, 10), LB, 0.65);
		Box(4, -51, 46, 1, Color(60, 230, 120), LB);
		bool helmet = level.levelnum < 5;
		Img(String.Format("PF%s%s", helmet ? "H" : "N", faceState), 7, -47, LB, 40);
		if (mo.health > 0 && mo.health < 25) Img("PFCRK2", 7, -47, LB, 40);
		else if (mo.health > 0 && mo.health < 50) Img("PFCRK1", 7, -47, LB, 40);

		// ---- gauges
		Box(52, -50, 132, 46, Color(0, 20, 10), LB, 0.6);
		int arm = GetArmorAmount();
		Gauge(70, -46, 20, mo.health / 100.0, mo.health < 25 ? Color(255, 60, 40) : Color(80, 255, 120), Color(20, 60, 30), "HP");
		Txt(SmallFont, String.Format("%d", mo.health), 182, -47, LB, Font.CR_WHITE, 0.6, 2);
		Gauge(70, -38, 20, arm / 100.0, Color(255, 200, 60), Color(50, 40, 10), "AR");
		double ki = p ? p.ki : 0;
		Gauge(70, -30, 20, ki / DBZPlayer.KI_MAX, Color(90, 220, 255), Color(10, 40, 60), "KI");
		bool dashOk = p && p.dashCooldown <= 0 && p.ki >= DBZPlayer.DASH_COST;
		bool jabOk = p && p.jabCooldown <= 0;
		Txt(SmallFont, "DASH", 58, -20, LB, dashOk ? Font.CR_CYAN : Font.CR_DARKGRAY);
		Txt(SmallFont, "JAB", 90, -20, LB, jabOk ? Font.CR_GOLD : Font.CR_DARKGRAY);
		int pl = mo.health * 53 + arm * 11 + int(ki) * 7;
		Txt(SmallFont, String.Format("PWR %d", pl), 116, -20, LB, Font.CR_GREEN);

		// ---- weapon & ammo
		let w = CPlayer.ReadyWeapon;
		if (w)
		{
			Box(-96, -32, 92, 28, Color(0, 20, 10), RB, 0.6);
			Txt(SmallFont, w.GetTag(), -8, -29, RB, Font.CR_GREEN, 0.6, 2);
			String am = w.Ammo1 ? String.Format("%d", w.Ammo1.Amount) : "INF";
			Txt(BigFont, am, -8, -20, RB, w.Ammo1 && w.Ammo1.Amount < w.AmmoUse1 * 3 ? Font.CR_RED : Font.CR_WHITE, 0.7, 2);
		}

		if (!p) return;

		// ---- scouter lock-on
		let t = p.scoutTarget;
		if (t && t.health > 0)
		{
			let e = DBZEnemy(t);
			int threat = e ? e.threat : 1;
			int tpl = t.SpawnHealth() * max(threat, 1) * 37 + (level.time % 7) * 3;	// the numbers jitter like a real scouter
			Box(-122, 70, 116, 31, Color(0, 40, 20), RT, 0.45);
			Txt(SmallFont, t.GetTag(), -8, 73, RT, t.bFRIENDLY ? Font.CR_CYAN : Font.CR_GREEN, 0.6, 2);
			String stars = "";
			for (int i = 0; i < min(threat, 9); i++) stars = stars .. "*";
			if (t.bFRIENDLY) stars = "ALLY";
			Txt(SmallFont, "THREAT " .. stars, -8, 82, RT, threat >= 5 ? Font.CR_RED : Font.CR_YELLOW, 0.55, 2);
			Txt(SmallFont, String.Format("PL %d", tpl), -8, 90, RT, Font.CR_GREEN, 0.55, 2);
			Box(-122, 99, 116.0 * t.health / max(t.SpawnHealth(), 1), 1, Color(40, 255, 80), RT);
		}

		// ---- beam warning
		if (p.beamWarnUntil > level.time && (level.time / 4) % 2 == 0)
			Txt(BigFont, "[! BEAM CHARGE !]", 0, 46, CT, Font.CR_RED, 0.8, 1);

		// ---- boss bar
		let b = p.bossTarget;
		if (b && b.health > 0)
		{
			Box(-102, 6, 204, 10, Color(0, 0, 0), CT, 0.7);
			Box(-100, 8, 200, 6, Color(120, 0, 20), CT);
			if (shownBoss > 0.002) Box(-100, 8, 200 * shownBoss, 6, Color(255, 40, 60), CT);
			Box(-100, 8, 200 * double(b.health) / b.SpawnHealth(), 2, Color(255, 200, 60), CT);
			Txt(SmallFont, b.GetTag(), 0, 17, CT, Font.CR_GOLD, 0.6, 1);
		}
	}
}

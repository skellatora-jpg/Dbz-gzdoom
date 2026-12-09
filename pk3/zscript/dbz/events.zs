// Story & world-interaction layer. Everything content-side is data in LANGUAGE:
//   DBZ_<MAP>_<id>      = "SPEAKER|line"                 codec dialogue
//   DBZW_<MAP>_<id>     = "Class:count,Class:count"      reinforcement wave spawned with the line
//   DBZCUT_<MAP>_<id>   = "<tics>"                       orbit cutscene (letterbox, player frozen)
//   DBZ_RADIO_<n>       = "SPEAKER|line"                 battle chatter on MAP05-07

class DBZStoryTrigger : Actor	// DoomEdNum 25100: arg0 = event id, arg1 = radius
{
	Default { +NOBLOCKMAP; +NOGRAVITY; +DONTSPLASH; +NOTONAUTOMAP; RenderStyle "None"; Radius 8; Height 8; }

	override void Tick()
	{
		double rad = args[1] > 0 ? args[1] : 160;
		for (int i = 0; i < MAXPLAYERS; i++)
		{
			if (!playeringame[i] || !players[i].mo) continue;
			let mo = players[i].mo;
			if (Distance2D(mo) <= rad && abs(mo.pos.z - pos.z) < 256)
			{
				let h = DBZStoryHandler(EventHandler.Find("DBZStoryHandler"));
				if (h) h.Fire(args[0], mo);
				Destroy();
				return;
			}
		}
	}
	States { Spawn: TNT1 A -1; Stop; }
}

class DBZKiVent : Actor	// DoomEdNum 25101: arg0 = launch velocity (default 20, about 200 units of lift)
{
	int cooldown;
	Default { +NOBLOCKMAP; +NOGRAVITY; +DONTSPLASH; Radius 32; Height 8; RenderStyle "None"; }

	override void Tick()
	{
		Super.Tick();
		if (level.time % 3 == 0)
			A_SpawnParticle(0x60C8FF, SPF_FULLBRIGHT, 24, 7, 0, frandom(-26, 26), frandom(-26, 26), 2, 0, 0, frandom(2, 5));
		if (cooldown > 0) { cooldown--; return; }
		for (int i = 0; i < MAXPLAYERS; i++)
		{
			if (!playeringame[i] || !players[i].mo) continue;
			let mo = players[i].mo;
			if (Distance2D(mo) < 40 && mo.pos.z <= mo.floorz + 4)
			{
				mo.vel.z = args[0] > 0 ? args[0] : 20;
				mo.A_StartSound("dbz/kivent", CHAN_BODY);
				cooldown = 10;
			}
		}
	}
	States { Spawn: TNT1 A -1; Stop; }
}

// "Big Battle" illusion (DoomEdNum 25103), placed out of bounds: distant ki clashes, beam struggles,
// explosions on the horizon, and flying fighters trading blows high above.
class DBZBattleFX : Actor
{
	int next;
	Default { +NOBLOCKMAP; +NOGRAVITY; +DONTSPLASH; +NOINTERACTION; RenderStyle "None"; }

	override void Tick()
	{
		if (--next > 0) return;
		next = random(20, 70);
		double h = ceilingz - floorz;
		Vector3 c = pos + (frandom(-384, 384), frandom(-384, 384), frandom(96, max(128, h - 32)));
		switch (random(0, 3))
		{
		case 0:		// explosion with far rumble
		{
			let e = Spawn("DBZExplosion", c);
			if (e) { e.scale *= 2.5; e.A_StartSound("dbz/boomfar", CHAN_AUTO, 0, 0.7, ATTN_NONE); }
			break;
		}
		case 1:		// beam struggle: two coloured streams meeting in a flash
		{
			Vector3 a = c + (-160, 0, 0), b = c + (160, 0, 0);
			for (int i = 0; i <= 16; i++)
			{
				double f = i / 16.0;
				Vector3 pa = a + (b - a) * f * 0.5, pb = b + (a - b) * f * 0.5;
				SpawnFlash(pa, 0x60C0FF, 40);
				SpawnFlash(pb, 0xFFD040, 40);
			}
			let e = Spawn("DBZPop", c);
			if (e) e.scale *= 3;
			break;
		}
		case 2:		// two fighters clash: afterimage pair + spark burst
		{
			for (int k = 0; k < 2; k++)
			{
				let ai = Spawn("DBZAfterimage", c + (k ? 24 : -24, 0, 0), NO_REPLACE);
				if (ai)
				{
					ai.sprite = GetSpriteIndex(k ? 'DZSR' : 'DZTR');
					ai.frame = 5;
					ai.angle = k ? 180 : 0;
					ai.scale = (0.6, 0.6);
				}
			}
			let s = Spawn("DBZSpark", c);
			if (s) { s.scale *= 3; s.A_StartSound("dbz/kijab", CHAN_AUTO, 0, 0.5, ATTN_NONE); }
			break;
		}
		default:	// chain of distant blasts walking across the horizon
		{
			for (int i = 0; i < 3; i++)
			{
				let e = Spawn("DBZExplosion", c + (i * 96, frandom(-40, 40), frandom(-24, 24)));
				if (e) { e.scale *= 1.6; e.A_SetTics(1 + i * 6); }
			}
			A_StartSound("dbz/boomfar", CHAN_AUTO, 0, 0.5, ATTN_NONE);
			break;
		}
		}
	}

	void SpawnFlash(Vector3 p, Color col, int life)
	{
		Vector3 o = p - pos;
		A_SpawnParticle(col, SPF_FULLBRIGHT, life, 10, 0, o.x, o.y, o.z, 0, 0, 0, 0, 0, 0, 1.0, -1, -0.15);
	}

	States { Spawn: TNT1 A -1; Stop; }
}

class DBZWeaponSpawner : Actor		// DoomEdNum 25210: the map's signature weapon pickup by level
{
	override void PostBeginPlay()
	{
		Super.PostBeginPlay();
		class<Actor> w = "DBZKiTorch";		// one new weapon per map, in rising power
		switch (level.levelnum)
		{
		case 1: w = "DBZMachinePistol"; break;
		case 2: w = "DBZKameBuster"; break;
		case 3: w = "DBZDodon"; break;
		case 4: w = "DBZLaserRifle"; break;
		case 5: w = "DBZGalick"; break;
		case 6: w = "DBZGatling"; break;
		case 7: w = "DBZSpiritLauncher"; break;
		}
		Spawn(w, pos, ALLOW_REPLACE);
		if (level.levelnum % 2) Spawn("DBZDragonRadar", Vec3Angle(40, angle + 90), ALLOW_REPLACE);
		if (level.levelnum >= 5) Spawn("DBZHeavyArmor", Vec3Angle(40, angle - 90), ALLOW_REPLACE);
		Destroy();
	}
	States { Spawn: TNT1 A -1; Stop; }
}

// Title screen camera: stands in the street and pans slowly across the battle.
class DBZTitleCam : Actor
{
	double base;
	Default { +NOBLOCKMAP; +NOGRAVITY; +NOINTERACTION; RenderStyle "None"; }
	override void PostBeginPlay() { Super.PostBeginPlay(); base = angle; }
	override void Tick()
	{
		angle = base + sin(level.time * 0.35) * 24;
		pitch = -3 + sin(level.time * 0.8) * 2;
	}
	States { Spawn: TNT1 A -1; Stop; }
}

// Cutscene camera: orbits a focus actor while players are frozen.
class DBZCutCam : Actor
{
	Actor focus;
	double orbit, dist, speed, zoff;
	Default { +NOBLOCKMAP; +NOGRAVITY; +NOINTERACTION; RenderStyle "None"; }
	override void Tick()
	{
		if (!focus) return;
		orbit += speed ? speed : 0.8;
		Vector3 fp = focus.pos + (0, 0, focus.height * 0.7);
		Vector2 p2 = focus.Vec2Angle(dist, orbit);
		SetOrigin((p2.x, p2.y, fp.z + (zoff ? zoff : 24)), true);
		angle = AngleTo(focus);
		pitch = -atan2(fp.z - (pos.z), max(Distance2D(focus), 1)) + 8;
	}
	States { Spawn: TNT1 A -1; Stop; }
}

class DBZStoryHandler : EventHandler
{
	String speaker, text, portrait;
	String objective;		// current HUD objective (LANGUAGE DBZ_OBJ_*)
	int timer, total;
	int cutTimer, cutTotal;
	DBZCutCam cam;
	int nextRadio, radioIdx;
	bool bossMusic;
	// live title screen
	bool isTitle;
	Array<double> spotX, spotY, spotZ;
	Array<int> spotSide;		// 1 = rebel ally, 0 = invader

	const HOLD = 35 * 5;

	// ------------------------------------------------------------------ input (KEYCONF aliases)
	override void NetworkProcess(ConsoleEvent e)
	{
		if (e.Player < 0 || !playeringame[e.Player]) return;
		let p = DBZPlayer(players[e.Player].mo);
		if (!p || cutTimer > 0) return;
		if (e.Name == "dbz_exit" && sv_cheats) { level.ExitLevel(0, false); return; }	// testing aid
		if (e.Name == "dbz_dash") p.TryDash();
		else if (e.Name == "dbz_kijab") p.TryKiJab();
	}

	static String Lookup(String key)
	{
		String s = StringTable.Localize("$" .. key);
		if (s.Length() == 0 || s == key) return "";
		return s;
	}

	// ------------------------------------------------------------------ codec
	void Say(String s, Actor activator)
	{
		int bar = s.IndexOf("|");
		if (bar >= 0) { speaker = s.Left(bar); text = s.Mid(bar + 1); }
		else { speaker = "RADIO"; text = s; }
		String up = speaker.MakeUpper();
		if (up.IndexOf("BLACK") >= 0) portrait = up.IndexOf("ANDROID") >= 0 ? "CPANDR" : "CPBLACK";
		else if (up.IndexOf("KOVAC") >= 0) portrait = "CPKOVAC";
		else if (up.IndexOf("MIRA") >= 0) portrait = "CPMIRA";
		else if (up.IndexOf("RIBBON") >= 0) portrait = "CPR7";
		else if (up.IndexOf("TERMINAL") >= 0) portrait = "CPTERM";
		else if (up.IndexOf("GENERAL") >= 0) portrait = "CPGEN";
		else if (up.IndexOf("PATROL") >= 0) portrait = "CPPATRL";
		else if (up.IndexOf("FROST") >= 0) portrait = "CPFROST";
		else portrait = "CPRADIO";
		total = timer = HOLD + text.Length();
		S_StartSound("dbz/radio", CHAN_VOICE, CHANF_UI);
	}

	void Fire(int id, Actor activator)
	{
		String m = level.MapName.MakeUpper();
		String s = Lookup(String.Format("DBZ_%s_%d", m, id));
		if (s.Length()) Say(s, activator);
		String w = Lookup(String.Format("DBZW_%s_%d", m, id));
		if (w.Length() && activator) SpawnWave(w, activator);
		String c = Lookup(String.Format("DBZCUT_%s_%d", m, id));
		if (c.Length() && activator) StartCutscene(c.ToInt(), activator);
		String o = Lookup(String.Format("DBZ_OBJ_%s_%d", m, id));
		if (o.Length()) SetObjective(o);
	}

	// ------------------------------------------------------------------ reinforcement waves
	void SpawnWave(String spec, Actor near)
	{
		Array<String> parts;
		spec.Split(parts, ",");
		for (int i = 0; i < parts.Size(); i++)
		{
			Array<String> kv;
			parts[i].Split(kv, ":");
			class<Actor> cls = kv[0];
			if (!cls) { Console.Printf("DBZ wave: unknown class %s", kv[0]); continue; }
			int n = kv.Size() > 1 ? kv[1].ToInt() : 1;
			for (int k = 0; k < n; k++) SpawnNear(cls, near);
		}
	}

	bool SpawnNear(class<Actor> cls, Actor near)
	{
		for (int tries = 0; tries < 24; tries++)
		{
			double a = near.angle + frandom(-100, 100);
			Vector2 p = near.Vec2Angle(frandom(220, 560), a);
			if (!level.IsPointInLevel((p.x, p.y, near.pos.z))) continue;
			Sector sec = level.PointInSector(p);
			String ft = TexMan.GetName(sec.GetTexture(Sector.floor));
			if (ft ~== "DBGRASS" || ft ~== "DBWASTE") continue;		// never spawn out of bounds
			double fz = sec.floorplane.ZAtPoint(p);
			let mo = Actor.Spawn(cls, (p.x, p.y, fz));
			if (!mo) continue;
			if (!mo.TestMobjLocation() || !mo.CheckSight(near)) { mo.Destroy(); continue; }
			mo.angle = mo.AngleTo(near);
			if (!mo.bFRIENDLY) mo.target = near;
			// arrival: Saiyans blink in, Saibamen sprout, everyone else lands from a pod streak
			mo.A_StartSound(cls is "DBZ_Saibaman" ? "dbz/saiba" : "dbz/vanish", CHAN_AUTO);
			for (int j = 0; j < 16; j++)
				mo.A_SpawnParticle(0xFFFFFF, SPF_FULLBRIGHT, 14, 5, 0, frandom(-16, 16), frandom(-16, 16), frandom(0, 56),
					frandom(-2, 2), frandom(-2, 2), frandom(0, 3));
			Actor.Spawn("DBZPop", mo.pos + (0, 0, 24));
			return true;
		}
		return false;
	}

	// ------------------------------------------------------------------ cutscenes
	void StartCutscene(int tics, Actor activator)
	{
		Actor focus = activator;
		let it = ThinkerIterator.Create("DBZBoss");
		DBZBoss b;
		double best = 1e9;
		while (b = DBZBoss(it.Next()))
		{
			if (b.health <= 0) continue;
			double d = b.Distance3D(activator);
			if (d < best && d < 3000) { best = d; focus = b; }
		}
		cam = DBZCutCam(Actor.Spawn("DBZCutCam", focus.pos));
		if (!cam) return;
		cam.focus = focus;
		cam.dist = focus == activator ? 128 : 220;
		cam.orbit = focus.angle - 40;
		cutTimer = cutTotal = max(tics, 35);
		for (int i = 0; i < MAXPLAYERS; i++)
		{
			if (!playeringame[i]) continue;
			players[i].camera = cam;
			players[i].cheats |= CF_TOTALLYFROZEN;
		}
	}

	void EndCutscene()
	{
		for (int i = 0; i < MAXPLAYERS; i++)
		{
			if (!playeringame[i]) continue;
			players[i].camera = players[i].mo;
			players[i].cheats &= ~CF_TOTALLYFROZEN;
		}
		if (cam) cam.Destroy();
		cam = null;
	}

	// ------------------------------------------------------------------ live title map
	static const class<Actor> TITLE_FOES[] = { "DBZ_FriezaScout", "DBZ_HoverElite", "DBZ_Saibaman", "DBZ_SaiyanRaider", "DBZ_FriezaScout", "DBZ_HeavyBruiser" };
	static const class<Actor> TITLE_ALLIES[] = { "DBZ_RRATraitor", "DBZ_RRATraitor", "DBZ_NamekAlly" };

	void SetObjective(String o)
	{
		if (o == objective) return;
		objective = o;
		if (level.time > 35) S_StartSound("dbz/scouter", CHAN_AUTO, CHANF_UI, 0.6);
	}

	override void WorldLoaded(WorldEvent e)
	{
		objective = Lookup("DBZ_OBJ_" .. level.MapName.MakeUpper());
		isTitle = (level.mapname ~== "TITLEMAP");
		if (!isTitle) return;
		let it = ThinkerIterator.Create("DBZEnemy");
		DBZEnemy m;
		while ((m = DBZEnemy(it.Next())))
		{
			spotX.Push(m.pos.x); spotY.Push(m.pos.y); spotZ.Push(m.pos.z);
			spotSide.Push(m.bFRIENDLY ? 1 : 0);
		}
		for (int i = 0; i < MAXPLAYERS; i++)
		{
			if (!playeringame[i] || !players[i].mo) continue;
			let mo = players[i].mo;
			players[i].cheats |= CF_NOTARGET | CF_GODMODE;
			mo.A_SetRenderStyle(0, STYLE_None);
			mo.bSHOOTABLE = false; mo.bSOLID = false;
			let tc = Actor.Spawn("DBZTitleCam", mo.pos + (0, 0, 52));
			tc.angle = mo.angle;
			players[i].camera = tc;
		}
		TitleProvoke();
	}

	void TitleProvoke()		// invaders pick a fight with the nearest rebel (the camera holder is invisible and untargetable)
	{
		let it = ThinkerIterator.Create("DBZEnemy");
		DBZEnemy m;
		Array<DBZEnemy> allies;
		while ((m = DBZEnemy(it.Next()))) if (m.bFRIENDLY && m.health > 0) allies.Push(m);
		if (!allies.Size()) return;
		it = ThinkerIterator.Create("DBZEnemy");
		while ((m = DBZEnemy(it.Next())))
		{
			if (m.bFRIENDLY || m.health <= 0 || (m.target && m.target.health > 0 && !m.target.player)) continue;
			DBZEnemy best = null; double bd = 1e9;
			foreach (a : allies) { double d = m.Distance2D(a); if (d < bd) { bd = d; best = a; } }
			m.target = best;
			if (m.SeeState && m.InStateSequence(m.CurState, m.SpawnState)) m.SetState(m.SeeState);
		}
	}

	void TitleTick()
	{
		if (level.time % 70 != 0) return;
		int foes = 0, allies = 0;
		let it = ThinkerIterator.Create("DBZEnemy");
		DBZEnemy m;
		while ((m = DBZEnemy(it.Next()))) if (m.health > 0) { if (m.bFRIENDLY) allies++; else foes++; }
		for (int side = 0; side < 2; side++)
		{
			int have = side ? allies : foes, want = side ? 7 : 9;
			if (have >= want || !spotX.Size()) continue;
			for (int tries = 0; tries < 12; tries++)
			{
				int k = random(0, spotX.Size() - 1);
				if (spotSide[k] != side) continue;
				class<Actor> cls = side ? TITLE_ALLIES[random(0, TITLE_ALLIES.Size() - 1)] : TITLE_FOES[random(0, TITLE_FOES.Size() - 1)];
				let a = Actor.Spawn(cls, (spotX[k], spotY[k], spotZ[k]), ALLOW_REPLACE);
				if (a && !a.TestMobjLocation()) { a.Destroy(); continue; }
				if (a) { Actor.Spawn("TeleportFog", a.pos, ALLOW_REPLACE); if (side) a.bFRIENDLY = true; }
				break;
			}
		}
		TitleProvoke();
	}

	override void WorldTick()
	{
		if (isTitle) { TitleTick(); return; }
		if (timer > 0) timer--;
		// boss music while a boss is engaged
		if (level.time % 35 == 0)
		{
			bool fighting = false;
			for (int i = 0; i < MAXPLAYERS; i++)
			{
				if (!playeringame[i]) continue;
				let p = DBZPlayer(players[i].mo);
				if (p && p.bossTarget && p.bossTarget.health > 0) fighting = true;
			}
			if (fighting != bossMusic) { bossMusic = fighting; S_ChangeMusic(fighting ? "D_DBZBOS" : "*"); }
		}
		if (cutTimer > 0 && --cutTimer == 0) EndCutscene();

		// battle chatter during the rebellion maps
		if (level.levelnum >= 5 && level.levelnum <= 7 && timer <= 0 && cutTimer <= 0 && level.time >= nextRadio)
		{
			if (nextRadio > 0)
			{
				String s = Lookup(String.Format("DBZ_RADIO_%d", 1 + radioIdx));
				if (!s.Length()) { radioIdx = 0; s = Lookup("DBZ_RADIO_1"); }
				radioIdx++;
				if (s.Length()) Say(s, null);
			}
			nextRadio = level.time + 35 * random(35, 60);
		}
	}

	override void WorldThingDied(WorldEvent e)
	{
		let t = e.Thing;
		if (!t) return;
		if (t is "DBZBoss" || t is "DBZ_BattleMech")
		{
			String m = level.MapName.MakeUpper();
			String key = String.Format("DBZ_%s_%d", m, t is "DBZ_FriezaGeneral" ? 9 : 8);
			if (t is "DBZ_BattleMech") key = String.Format("DBZ_%s_9", m);
			String s = Lookup(key);
			if (s.Length()) Say(s, null);
			String o = Lookup(key.Mid(0, 4) .. "OBJ_" .. key.Mid(4));
			if (!o.Length() && t is "DBZBoss") o = Lookup("DBZ_OBJ_BOSS");
			if (o.Length()) SetObjective(o);
			for (int i = 0; i < MAXPLAYERS; i++)
			{
				if (!playeringame[i]) continue;
				let p = DBZPlayer(players[i].mo);
				if (p && p.bossTarget == t) p.bossTarget = null;
			}
		}
	}

	ui void DrawTitle()
	{
		double sw = Screen.GetWidth(), sh = Screen.GetHeight();
		int bar = int(sh * 0.09);
		Screen.Clear(0, 0, int(sw), bar, 0);
		Screen.Clear(0, int(sh) - bar, int(sw), int(sh), 0);
		if (menuactive) { Screen.Dim(0, 0.45, 0, bar, int(sw), int(sh) - 2 * bar); return; }
		TextureID logo = TexMan.CheckForTexture("DBZLOGO", TexMan.Type_Any);
		if (logo.IsValid())
		{
			double lw = min(sw * 0.62, sh * 1.1), lh = lw * 95 / 275;
			double bob = sin(level.time * 3) * sh * 0.006;
			Screen.DrawTexture(logo, false, (sw - lw) / 2, sh * 0.1 + bob, DTA_DestWidthF, lw, DTA_DestHeightF, lh);
		}
		double sc = sh / 240.0;
		String msg = "PRESS ANY KEY";
		if ((level.time / 18) % 2)
			Screen.DrawText(BigFont, Font.CR_GOLD, (sw - BigFont.StringWidth(msg) * sc * 0.8) / 2, sh - bar - 30 * sc, msg,
				DTA_ScaleX, sc * 0.8, DTA_ScaleY, sc * 0.8);
		String sub = "A FAN-MADE BOOMER SHOOTER  -  GZDOOM + FREEDOOM";
		Screen.DrawText(SmallFont, Font.CR_WHITE, (sw - SmallFont.StringWidth(sub) * sc * 0.6) / 2, sh - bar + 4 * sc, sub,
			DTA_ScaleX, sc * 0.6, DTA_ScaleY, sc * 0.6);
	}

	// ------------------------------------------------------------------ overlay: letterbox + codec
	override void RenderOverlay(RenderEvent e)
	{
		if (automapactive) return;
		if (isTitle) { DrawTitle(); return; }
		let hud = DBZScouterHUD(StatusBar);
		if (hud && cutTimer <= 0) hud.DrawScouter();
		double sw = Screen.GetWidth(), sh = Screen.GetHeight();
		double sc = sh / 240.0;

		if (cutTimer > 0)
		{
			double k = min(1.0, min(cutTotal - cutTimer, cutTimer) / 12.0);
			int bar = int(sh * 0.12 * k);
			Screen.Clear(0, 0, int(sw), bar, 0);
			Screen.Clear(0, int(sh) - bar, int(sw), int(sh), 0);
		}

		if (timer <= 0) return;
		int x = int(sw * 0.02), y = int(sw * 136 / 1344.0);	// below the stage readout
		int w = int(min(sw * 0.62, 420 * sc)), h = int(58 * sc);
		Screen.Dim(0x001018, 0.8, x, y, w, h);
		int b = max(1, int(sc));
		Screen.Clear(x, y, x + w, y + b, 0x40E0FF);
		Screen.Clear(x, y + h - b, x + w, y + h, 0x40E0FF);
		Screen.Clear(x, y, x + b, y + h, 0x40E0FF);
		Screen.Clear(x + w - b, y, x + w, y + h, 0x40E0FF);

		// portrait with codec scanline flicker
		int age = total - timer;
		bool typing = int(text.Length()) > age * 2;
		String face = portrait;
		if (TexMan.CheckForTexture(portrait .. "1", TexMan.Type_Any).IsValid())
		{
			if (age < 8) face = "CPSTAT" .. (1 + (age / 2) % 3);
			else face = portrait .. ((typing && (age / 4) % 2) ? "2" : "1");
		}
		TextureID tex = TexMan.CheckForTexture(face, TexMan.Type_Any);
		int px = x + int(6 * sc), py = y + int(7 * sc), ps = int(44 * sc);
		if (tex.IsValid())
			Screen.DrawTexture(tex, false, px, py, DTA_DestWidth, ps, DTA_DestHeight, ps,
				DTA_Alpha, (age < 8 && face == portrait) ? 0.4 + 0.075 * age : 1.0);
		for (int sl = 0; sl < ps; sl += max(2, int(2 * sc)))
			Screen.Dim(0x000000, 0.18, px, py + sl, ps, 1);

		int tx = x + int(56 * sc);
		Screen.DrawText(SmallFont, Font.CR_GOLD, tx, y + int(6 * sc), speaker, DTA_ScaleX, sc, DTA_ScaleY, sc);
		int shown = min(text.Length(), (total - timer) * 2);
		double bs = sc * 0.72;
		int wrapw = int((w - 62 * sc) / bs);
		BrokenLines bl = SmallFont.BreakLines(text.Left(shown), wrapw);
		int first = max(0, bl.Count() - 5);
		for (int i = first; i < bl.Count(); i++)
			Screen.DrawText(SmallFont, Font.CR_WHITE, tx, y + int(17 * sc + (i - first) * 7.5 * sc), bl.StringAt(i),
				DTA_ScaleX, bs, DTA_ScaleY, bs);
	}
}

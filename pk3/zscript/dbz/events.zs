// Story & world-interaction layer: codec dialogue triggers, ki-vents, and the codec panel overlay.
// Dialogue lives in LANGUAGE as  DBZ_<MAP>_<id> = "SPEAKER|line"  so writers never touch code.

class DBZStoryTrigger : Actor	// DoomEdNum 25100 — arg0 = event id, arg1 = radius
{
	Default
	{
		+NOBLOCKMAP; +NOGRAVITY; +DONTSPLASH; +NOTONAUTOMAP;
		RenderStyle "None"; Radius 8; Height 8;
	}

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

class DBZKiVent : Actor	// DoomEdNum 25101 — arg0 = launch velocity (default 20 ≈ 200 units of lift)
{
	int cooldown;

	Default
	{
		+NOBLOCKMAP; +NOGRAVITY; +DONTSPLASH;
		Radius 32; Height 8; RenderStyle "None";
	}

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

class DBZStoryHandler : EventHandler
{
	String speaker, text;
	int timer, total;

	const HOLD = 35 * 5;

	void Fire(int id, Actor activator)
	{
		String key = String.Format("DBZ_%s_%d", level.MapName.MakeUpper(), id);
		String s = StringTable.Localize("$" .. key);
		if (s.Length() == 0 || s == key) return;
		int bar = s.IndexOf("|");
		if (bar >= 0) { speaker = s.Left(bar); text = s.Mid(bar + 1); }
		else { speaker = "RADIO"; text = s; }
		total = timer = HOLD + text.Length();
		if (activator) activator.A_StartSound("dbz/radio", CHAN_VOICE, CHANF_UI);
	}

	override void WorldTick()
	{
		if (timer > 0) timer--;
	}

	override void RenderOverlay(RenderEvent e)
	{
		if (timer <= 0 || automapactive) return;
		double sw = Screen.GetWidth(), sh = Screen.GetHeight();
		double sc = sh / 240.0;
		int x = int(sw * 0.02), y = int(sh * 0.03);
		int w = int(min(sw * 0.62, 420 * sc)), h = int(58 * sc);

		Screen.Dim(0x001018, 0.8, x, y, w, h);
		int b = max(1, int(sc));
		Screen.Clear(x, y, x + w, y + b, 0x40E0FF);
		Screen.Clear(x, y + h - b, x + w, y + h, 0x40E0FF);
		Screen.Clear(x, y, x + b, y + h, 0x40E0FF);
		Screen.Clear(x + w - b, y, x + w, y + h, 0x40E0FF);

		// portrait frame (art arrives with the HUD milestone)
		int ps = int(44 * sc);
		Screen.Clear(x + int(6 * sc), y + int(7 * sc), x + int(6 * sc) + ps, y + int(7 * sc) + ps, 0x203040);
		Screen.DrawText(SmallFont, Font.CR_CYAN, x + int(14 * sc), y + int(24 * sc), "((o))",
			DTA_ScaleX, sc, DTA_ScaleY, sc);

		int tx = x + int(56 * sc);
		Screen.DrawText(SmallFont, Font.CR_GOLD, tx, y + int(6 * sc), speaker, DTA_ScaleX, sc, DTA_ScaleY, sc);

		int shown = min(text.Length(), (total - timer) * 2);
		String part = text.Left(shown);
		double bs = sc * 0.72;		// body text a bit smaller than the speaker name
		int wrapw = int((w - 62 * sc) / bs);
		BrokenLines bl = SmallFont.BreakLines(part, wrapw);
		int first = max(0, bl.Count() - 5);	// scroll: always show the newest 5 lines
		for (int i = first; i < bl.Count(); i++)
		{
			Screen.DrawText(SmallFont, Font.CR_WHITE, tx, y + int(17 * sc + (i - first) * 7.5 * sc), bl.StringAt(i),
				DTA_ScaleX, bs, DTA_ScaleY, bs);
		}
	}
}

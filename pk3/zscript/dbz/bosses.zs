// Bosses: bullet-hell patterns plus a mid-fight transformation. Map things carry a Door_Open death
// special, so killing a boss always opens the way forward and the map can't soft-lock.

class DBZBoss : DBZEnemy
{
	bool phase2, transforming;
	int pat;
	double spin;

	Default
	{
		+BOSS; +DONTMORPH; +NORADIUSDMG; +NOTARGET; +MISSILEMORE; +MISSILEEVENMORE; +FLOAT; +NOGRAVITY;
		+NOINFIGHTING; PainChance 8; Mass 5000; FloatSpeed 5; Scale 0.9; DBZEnemy.Threat 9;
		PainSound "dbz/grunt"; DeathSound "dbz/boomfar";
	}

	override int DamageMobj(Actor inflictor, Actor source, int damage, Name mod, int flags, double angle)
	{
		if (transforming) return 0;
		int r = Super.DamageMobj(inflictor, source, damage, mod, flags, angle);
		if (!phase2 && health > 0 && health < SpawnHealth() / 2)
		{
			phase2 = true;
			transforming = true;
			ClearBeam();
			SetStateLabel("Transform");
		}
		return r;
	}

	override void Tick()
	{
		Super.Tick();
		if (bDestroyed) return;
		if (health > 0 && level.time % 10 == 0) WarnPlayersBoss();
	}

	// ring of projectiles around the boss; gapDeg > 0 leaves a safe lane centred on gapAt
	void Ring(class<Actor> cls, int count, double z, double gapAt = 0, double gapDeg = 0, double pitchv = 0)
	{
		for (int i = 0; i < count; i++)
		{
			double a = angle + i * 360.0 / count;
			if (gapDeg > 0 && abs(DeltaAngle(a, gapAt)) < gapDeg * 0.5) continue;
			A_SpawnProjectile(cls, z, 0, a, CMF_AIMDIRECTION | CMF_ABSOLUTEANGLE, pitchv);
		}
	}

	void SpiralTick(class<Actor> cls, int arms, double z, double step)
	{
		spin += step;
		for (int i = 0; i < arms; i++)
			A_SpawnProjectile(cls, z, 0, spin + i * 360.0 / arms, CMF_AIMDIRECTION | CMF_ABSOLUTEANGLE, 0);
	}

	void TransformFX(class<Actor> auraCls)
	{
		A_StartSound("dbz/powerup", CHAN_VOICE);
		A_QuakeEx(4, 4, 3, 50, 0, 2048, "", QF_SCALEDOWN);
		let a = Spawn(auraCls, pos);
		if (a) { a.master = self; a.scale = scale * 1.4; }
		for (int i = 0; i < 40; i++)
			A_SpawnParticle(0xFFFFFF, SPF_FULLBRIGHT, 30, 8, 0, 0, 0, height / 2,
				frandom(-8, 8), frandom(-8, 8), frandom(-4, 8));
	}

	void BossDeathFX()
	{
		SpawnBlastFX(64);
		A_QuakeEx(3, 3, 2, 12, 0, 2048, "", QF_SCALEDOWN);
	}
}

// ---------------------------------------------------------------------------------------------
class DBZ_BioAndroid : DBZBoss		// MAP04 — the RRA's own Bio-Android commander turns on everyone
{
	Default
	{
		Tag "Bio-Android Black"; Health 2600; Radius 28; Height 80; Speed 10; SeeSound "dbz/powerup";
		Obituary "%o was absorbed by the Bio-Android.";
	}

	States
	{
	Spawn: DZAN B 10 A_Look; Loop;
	See:   DZAN ABCD 4 DBZChase(true); Loop;
	Missile:
		DZAN E 0 { pat = random(0, phase2 ? 4 : 3); }
		DZAN E 0 A_JumpIf(pat == 0, "Spiral");
		DZAN E 0 A_JumpIf(pat == 1, "Sweep");
		DZAN E 0 A_JumpIf(pat == 2, "Beam");
		DZAN E 0 A_JumpIf(pat == 4, "Barrage");
	Vanish:
		DZAN B 5 ZVanishBlink(160, 320);
		DZAN B 5 ZVanishBlink(160, 320);
		DZAN B 5 ZVanishBlink(160, 320);
		DZAN F 4 Bright { A_FaceTarget(); for (int i = -2; i <= 2; i++) A_SpawnProjectile("DBZOrbGold", 48, 0, i * 9); }
		DZAN E 10;
		Goto See;
	Spiral:
		DZAN M 20 { A_StartSound("dbz/charge", CHAN_WEAPON); spin = angle; pat = 0; }
	SpiralLoop:
		DZAN F 2 Bright
		{
			SpiralTick("DBZOrbRed", phase2 ? 5 : 3, 44, 9);
			if (++pat >= (phase2 ? 50 : 36)) return ResolveState("SpiralEnd");
			return ResolveState(null);
		}
		Loop;
	SpiralEnd:
		DZAN E 20;
		Goto See;
	Sweep:		// knee-high ring: jump or hover over it
		DZAN M 18 { A_StartSound("dbz/charge", CHAN_WEAPON); bNOGRAVITY = false; }
		DZAN F 6 Bright { A_StartSound("dbz/pound", CHAN_BODY); Ring("DBZSweepOrb", 28, 8); A_QuakeEx(2, 2, 2, 10, 0, 1024, "", QF_SCALEDOWN); }
		DZAN E 0 A_JumpIf(!phase2, "SweepEnd");
		DZAN M 16;
		DZAN F 6 Bright Ring("DBZSweepOrb", 28, 8, 0, 0);
	SweepEnd:
		DZAN E 12 { bNOGRAVITY = true; }
		Goto See;
	Beam:
		DZAN M 0 BeamChargeStart(phase2 ? "DBZAuraGold" : "DBZAuraRed");
	BeamLoop:
		DZAN M 1 Bright
		{
			BeamChargeTick(phase2 ? 30 : 40, Color(0xFF6040));
			if (beamCharge >= (phase2 ? 30 : 40)) return ResolveState("BeamFire");
			return ResolveState(null);
		}
		Loop;
	BeamFire:
		DZAN F 18 Bright FireBeam(phase2 ? 60 : 45, "DBZBeamSegRed", Color(0xFF6040), 6);
		DZAN E 14;
		Goto See;
	Barrage:	// phase 2: aimed gapped rings in quick succession
		DZAN M 12 A_FaceTarget;
		DZAN N 6 Bright Ring("DBZOrbRed", 24, 44, angle + 180, 40);
		DZAN N 6 Bright Ring("DBZOrbGold", 24, 44, angle + 165, 40);
		DZAN N 6 Bright Ring("DBZOrbRed", 24, 44, angle + 195, 40);
		DZAN E 16;
		Goto See;
	Transform:
		DZAN N 70 { TransformFX("DBZAuraGold"); A_SetSpeed(14); }
		DZAN M 0 { transforming = false; }
		Goto See;
	Pain:  DZAN G 6 { ClearBeam(); A_Pain(); } Goto See;
	Death:
		DZAN G 0 { ClearBeam(); A_Scream(); bNOGRAVITY = false; bFLOAT = false; }
		DZAN GGGG 8 BossDeathFX();
		DZAN H 6 BossDeathFX();
		DZAN I 6 BossDeathFX();
		DZAN J 6 { BossDeathFX(); A_NoBlocking(); }
		DZAN K 6 A_Explode(40, 160, XF_NOTMISSILE);
		DZAN L -1 A_BossDeath;
		Stop;
	}
}

// ---------------------------------------------------------------------------------------------
class DBZ_FriezaGeneral : DBZBoss		// MAP08 — the Frieza Force's elite general
{
	Default
	{
		Tag "Frieza Force Elite General"; Health 3400; Radius 24; Height 72; Speed 12; SeeSound "dbz/scouter";
		Obituary "%o got death-beamed by the Elite General.";
	}

	States
	{
	Spawn: DZGN B 10 A_Look; Loop;
	See:   DZGN ABCD 3 DBZChase(true); Loop;
	Missile:
		DZGN E 0 { pat = random(0, phase2 ? 4 : 3); }
		DZGN E 0 A_JumpIf(pat == 0, "GapRings");
		DZGN E 0 A_JumpIf(pat == 1, "DeathBeams");
		DZGN E 0 A_JumpIf(pat == 2, "Homing");
		DZGN E 0 A_JumpIf(pat == 4, "Supernova");
	Blink:
		DZGN B 4 ZVanishBlink(128, 300);
		DZGN B 4 ZVanishBlink(128, 300);
		DZGN F 4 Bright { A_FaceTarget(); for (int i = -1; i <= 1; i++) A_SpawnProjectile("DBZMagentaBlast", 40, 0, i * 6); }
		DZGN E 8;
		Goto See;
	GapRings:	// rings with a rotating safe lane — find the gap
		DZGN M 16 { A_StartSound("dbz/charge", CHAN_WEAPON); spin = (target ? AngleTo(target) : angle) + 180 + frandom(-40, 40); pat = 0; }
	GapLoop:
		DZGN F 8 Bright
		{
			Ring("DBZOrbRed", 36, 40, spin, phase2 ? 34 : 46);
			spin += frandom(-35, 35);
			if (++pat >= (phase2 ? 6 : 4)) return ResolveState("GapEnd");
			return ResolveState(null);
		}
		Loop;
	GapEnd:
		DZGN E 14;
		Goto See;
	DeathBeams:	// three quick finger beams, each with a short visible telegraph
		DZGN E 0 { pat = 0; }
	DBLoop:
		DZGN E 0 BeamChargeStart("DBZAuraRed");
	DBCharge:
		DZGN E 1 Bright
		{
			BeamChargeTick(phase2 ? 14 : 20, Color(0xFF40C0));
			if (beamCharge >= (phase2 ? 14 : 20)) return ResolveState("DBFire");
			return ResolveState(null);
		}
		Loop;
	DBFire:
		DZGN N 6 Bright FireBeam(22, "DBZBeamSegRed", Color(0xFF40C0), 10);
		DZGN E 0 { pat++; if (pat < 3) return ResolveState("DBLoop"); return ResolveState(null); }
		DZGN E 14;
		Goto See;
	Homing:
		DZGN M 12 A_FaceTarget;
		DZGN N 4 Bright { for (int i = 0; i < (phase2 ? 8 : 5); i++) A_SpawnProjectile("DBZHomingOrb", 44, 0, frandom(-70, 70), CMF_AIMDIRECTION, frandom(-25, -5)); }
		DZGN E 18;
		Goto See;
	Supernova:	// phase 2: a big slow purple sphere surrounded by a double spiral
		DZGN M 24 { A_StartSound("dbz/charge", CHAN_WEAPON); spin = angle; pat = 0; }
		DZGN F 4 Bright A_SpawnProjectile("DBZPurpleSphere", 56, 0, 0);
	NovaLoop:
		DZGN F 2 Bright
		{
			SpiralTick("DBZOrbGold", 2, 40, 13);
			SpiralTick("DBZOrbRed", 2, 40, -26);
			spin += 13;
			if (++pat >= 40) return ResolveState("SpiralEnd");
			return ResolveState(null);
		}
		Loop;
	SpiralEnd:
		DZGN E 16;
		Goto See;
	Transform:
		DZGN N 80 { TransformFX("DBZAuraRed"); A_SetSpeed(16); }
		DZGN M 0 { transforming = false; }
		Goto See;
	Pain:  DZGN G 5 { ClearBeam(); A_Pain(); } Goto See;
	Death:
		DZGN G 0 { ClearBeam(); A_Scream(); bNOGRAVITY = false; bFLOAT = false; }
		DZGN GGGGGG 7 BossDeathFX();
		DZGN H 6 BossDeathFX();
		DZGN I 6 BossDeathFX();
		DZGN J 6 { BossDeathFX(); A_NoBlocking(); }
		DZGN K 8 A_Explode(40, 160, XF_NOTMISSILE);
		DZGN L -1 A_BossDeath;
		Stop;
	}
}

// ---------------------------------------------------------------------------------------------
// The other four bosses share the two proven pattern sets above, each with its own art and tuning.

class DBZ_SaiyanCaptain : DBZ_FriezaGeneral		// MAP03: blink-heavy, quick finger beams, homing ki
{
	Default
	{
		Tag "Saiyan Vanguard Captain"; Health 1500; Speed 13; Radius 20; Height 64; DBZEnemy.Outfits "DZK4";
		SeeSound "dbz/scouter"; Obituary "%o was crushed by the Saiyan Vanguard Captain.";
	}
}

class DBZ_Berserker : DBZ_BioAndroid			// MAP04: the RRA's escaped captive Saiyan. Grounded, huge, relentless
{
	Default
	{
		Tag "Legendary Berserker"; Health 2400; Speed 11; Radius 30; Height 92; Scale 1.0; DBZEnemy.Outfits "DZK2";
		-FLOAT; -NOGRAVITY; SeeSound "dbz/powerup"; Obituary "%o was torn apart by the Legendary Berserker.";
	}
	override void Tick()
	{
		Super.Tick();
		if (!bDestroyed && health > 0) { bNOGRAVITY = false; bFLOAT = false; }	// never takes off
	}
}

class DBZ_SaiyanKing : DBZ_BioAndroid			// MAP06: royal spirals, double sweeps and a crimson beam
{
	Default
	{
		Tag "Saiyan King"; Health 2600; Speed 10; Radius 24; Height 76; DBZEnemy.Outfits "DZK1";
		SeeSound "dbz/powerup"; Obituary "%o kneeled before the Saiyan King.";
	}
}

class DBZ_DemonWarlord : DBZ_FriezaGeneral		// MAP07: the Frieza Force's monster holds the Citadel
{
	Default
	{
		Tag "Demon Warlord"; Health 3000; Speed 11; Radius 30; Height 90; Scale 1.0; DBZEnemy.Outfits "DZK3";
		SeeSound "dbz/pound"; Obituary "%o was devoured by the Demon Warlord.";
	}
}

class DBZ_FrostTyrant : DBZ_FriezaGeneral		// MAP09: the Frost Demon overlord aboard his flagship (final boss)
{
	Default
	{
		Tag "Frost Demon Overlord"; Health 4200; Speed 14; Radius 22; Height 76; DBZEnemy.Outfits "DZFT";
		SeeSound "dbz/powerup"; Obituary "%o was erased by the Frost Demon Overlord.";
	}
}

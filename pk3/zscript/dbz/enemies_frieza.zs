// Frieza Force invaders.
// Frame letters (all characters): A-D walk, E wind-up/aim, F fire, M charge pose, G pain, H-K death, L corpse.

class DBZ_FriezaScout : DBZEnemy		// 3-round magenta bursts, strafes
{
	Default
	{
		DBZEnemy.Outfits "DZSC DZX1 DZX2 DZX3 DZX9";
		Tag "Frieza Scout Trooper"; Health 45; Radius 16; Height 56; Speed 9; PainChance 200; Mass 100;
		SeeSound "dbz/scouter"; ActiveSound "dbz/scouter"; DBZEnemy.Threat 1;
		Obituary "%o was cut down by a Frieza Scout Trooper.";
		DropItem "PulseCell", 96, 10;
	}
	States
	{
	Spawn: DZSC B 10 A_Look; Loop;
	See:   DZSC ABCD 4 DBZChase(true); Loop;
	Missile:
		DZSC E 8 A_FaceTarget;
		DZSC F 3 Bright A_SpawnProjectile("DBZMagentaBlast", 32, 0, frandom(-3, 3));
		DZSC E 3 A_FaceTarget;
		DZSC F 3 Bright A_SpawnProjectile("DBZMagentaBlast", 32, 0, frandom(-3, 3));
		DZSC E 3 A_FaceTarget;
		DZSC F 3 Bright A_SpawnProjectile("DBZMagentaBlast", 32, 0, frandom(-3, 3));
		DZSC E 6;
		Goto See;
	Pain:  DZSC G 3; DZSC G 3 A_Pain; Goto See;
	Death: DZSC H 4; DZSC I 4 A_Scream; DZSC J 4 A_NoBlocking; DZSC K 4; DZSC L -1; Stop;
	XDeath: TNT1 A 1 DBZGib(); Stop;
	}
}

class DBZ_HoverElite : DBZEnemy			// jet hover, angled spreads, spirals down in smoke
{
	Default
	{
		DBZEnemy.Outfits "DZHV DZX4 DZX5";
		Tag "Hover-Jet Elite"; Health 110; Radius 16; Height 56; Speed 8; PainChance 120; Mass 120;
		+FLOAT; +NOGRAVITY; FloatSpeed 4; SeeSound "dbz/scouter"; DBZEnemy.Threat 2;
		Obituary "%o was strafed by a Hover-Jet Elite.";
		DropItem "PulseCell", 128, 20;
	}
	void HoverFallTick()
	{
		angle += 25;
		if (level.time % 2 == 0) Spawn("DBZSmoke", pos + (0, 0, height * 0.5));
		if (pos.z <= floorz + 2) SetStateLabel("Crash");
	}
	States
	{
	Spawn: DZHV B 10 A_Look; Loop;
	See:   DZHV ABCD 4 DBZChase(true); Loop;
	Missile:
		DZHV E 10 A_FaceTarget;
		DZHV F 4 Bright
		{
			for (int i = -1; i <= 1; i++) A_SpawnProjectile("DBZYellowBolt", 36, 0, i * 9);
		}
		DZHV E 6 A_FaceTarget;
		DZHV F 4 Bright
		{
			for (int i = -2; i <= 2; i++) A_SpawnProjectile("DBZYellowBolt", 36, 0, i * 6, 0, -4);
		}
		DZHV E 8;
		Goto See;
	Pain:  DZHV G 3; DZHV G 3 A_Pain; Goto See;
	Death:
		DZHV G 0 { bNOGRAVITY = false; bFLOAT = false; A_Scream(); A_NoBlocking(); vel.z = 3; }
	Falling:
		DZHV H 2 HoverFallTick();
		Loop;
	Crash:
		DZHV J 3 SpawnBlastFX(8);
		DZHV K 4;
		DZHV L -1;
		Stop;
	XDeath: TNT1 A 1 { DBZGib(); SpawnBlastFX(4); } Stop;
	}
}

class DBZ_Saibaman : DBZEnemy			// zig-zag rusher, leaping lunge, detonates if killed up close
{
	Default
	{
		Tag "Bio-Saibaman"; Health 60; Radius 14; Height 44; Speed 14; PainChance 160; Mass 60; Damage 3;
		SeeSound "dbz/saiba"; ActiveSound "dbz/saiba"; DBZEnemy.Threat 1; Scale 0.72;
		Obituary "%o was ambushed by a Saibaman."; BloodColor "Green";
	}
	void Zigzag()
	{
		A_Chase();
		if (target && health > 0 && random(0, 255) < 60) Thrust(5, angle + (random(0, 1) ? 70 : -70));
	}
	States
	{
	Spawn: DZSB A 10 A_Look; Loop;
	See:   DZSB ABCD 3 Zigzag(); Loop;
	Missile:
		DZSB E 0 A_Jump(100, "Spit");
		DZSB E 10 A_FaceTarget;
		DZSB F 4 { A_SkullAttack(20); A_StartSound("dbz/saiba", CHAN_VOICE); }
		DZSB EF 4;
		Goto Missile + 3;
	Spit:			// chest glows, then it hocks a ki fireball
		DZSB O 8 Bright A_FaceTarget;
		DZSB P 5 Bright A_SpawnProjectile("DBZYellowBolt", 24);
		DZSB E 6;
		Goto See;
	Pain:  DZSB G 3; DZSB G 3 A_Pain; Goto See;
	Death:
		DZSB G 0 A_JumpIf(target && Distance3D(target) < 170, "SelfDestruct");
		DZSB H 4; DZSB I 4 A_Scream; DZSB J 4 A_NoBlocking; DZSB K 4; DZSB L -1; Stop;
	SelfDestruct:
		DZSB N 5 Bright { A_NoBlocking(); A_StartSound("dbz/charge", CHAN_VOICE, CHANF_DEFAULT, 1.0, ATTN_NORM, 1.8); }
		DZSB M 4 Bright;
		DZSB Q 4 Bright;
		DZSB M 3 Bright;
		DZSB Q 3 Bright;
		DZSB S 4 Bright { A_Explode(70, 150, 0); SpawnBlastFX(4); DBZGib(0x50E040); A_QuakeEx(2, 2, 1, 10, 0, 512, "", QF_SCALEDOWN); }
		DZSB S 3 Bright A_FadeOut(0.5);
		Stop;
	XDeath: TNT1 A 1 DBZGib(0x50E040); Stop;
	}
}

class DBZ_HeavyBruiser : DBZEnemy		// telegraphed ground-pound shockwave ring + heavy purple spheres
{
	Default
	{
		DBZEnemy.Outfits "DZBR DZX6 DZX7";
		Tag "Frieza Heavy Bruiser"; Health 480; Radius 24; Height 72; Speed 7; PainChance 40; Mass 600;
		Scale 0.95; SeeSound "dbz/grunt"; DBZEnemy.Threat 3; +MISSILEMORE;
		Obituary "%o was flattened by a Heavy Bruiser."; DropItem "DodonShell", 160, 8;
	}
	States
	{
	Spawn: DZBR B 10 A_Look; Loop;
	See:   DZBR ABCD 5 DBZChase(); Loop;
	Missile:
		DZBR E 0 A_Jump(110, "Pound");
		DZBR E 12 A_FaceTarget;
		DZBR F 6 Bright A_SpawnProjectile("DBZPurpleSphere", 40);
		DZBR E 8 A_FaceTarget;
		DZBR F 6 Bright A_SpawnProjectile("DBZPurpleSphere", 40, 0, frandom(-6, 6));
		DZBR E 8;
		Goto See;
	Pound:			// ~1s telegraph: red aura + charge whine, then a floor ring you must jump or dash over
		DZBR M 0 { BeamChargeStart("DBZAuraRed"); }
		DZBR M 34 Bright;
		DZBR F 6
		{
			ClearBeam();
			A_StartSound("dbz/pound", CHAN_WEAPON);
			A_QuakeEx(3, 3, 3, 15, 0, 640, "", QF_SCALEDOWN);
			for (int i = 0; i < 24; i++) A_SpawnProjectile("DBZShockSeg", 4, 0, i * 15, CMF_AIMDIRECTION);
		}
		DZBR E 12;
		Goto See;
	Melee:
		DZBR E 6 A_FaceTarget;
		DZBR F 6 A_CustomMeleeAttack(28, "dbz/kijab");
		Goto See;
	Pain:  DZBR G 4 ClearBeam(); DZBR G 4 A_Pain; Goto See;
	Death: DZBR H 5; DZBR I 5 A_Scream; DZBR J 5 A_NoBlocking; DZBR K 5; DZBR L -1; Stop;
	XDeath: TNT1 A 1 { DBZGib(); SpawnBlastFX(16); } Stop;
	}
}

class DBZ_Insectoid : DBZ_Saibaman		// the earlier bio-insect art: same rusher, no spit
{
	Default { Tag "Bio-Insectoid"; }
	States
	{
	Spawn: DZIN B 10 A_Look; Loop;
	See:   DZIN ABCD 3 Zigzag(); Loop;
	Missile:
		DZIN E 10 Bright A_FaceTarget;
		DZIN F 4 Bright { A_SkullAttack(20); A_StartSound("dbz/saiba", CHAN_VOICE); }
		DZIN EF 4 Bright;
		Goto Missile + 2;
	Pain:  DZIN G 3; DZIN G 3 A_Pain; Goto See;
	Death:
		DZIN G 0 A_JumpIf(target && Distance3D(target) < 170, "SelfDestruct");
		DZIN H 4; DZIN I 4 A_Scream; DZIN J 4 A_NoBlocking; DZIN K 4; DZIN L -1; Stop;
	SelfDestruct:
		DZIN M 5 Bright { A_NoBlocking(); A_StartSound("dbz/charge", CHAN_VOICE, CHANF_DEFAULT, 1.0, ATTN_NORM, 1.8); }
		DZIN E 4 Bright;
		DZIN M 4 Bright;
		DZIN E 3 Bright;
		TNT1 A 1 { A_Explode(70, 150, 0); SpawnBlastFX(4); DBZGib(0x50E040); A_QuakeEx(2, 2, 1, 10, 0, 512, "", QF_SCALEDOWN); }
		Stop;
	XDeath: TNT1 A 1 DBZGib(0x50E040); Stop;
	}
}

class DBZ_SaibamanSpawner : RandomSpawner	// DoomEdNum 25003: mostly Saibamen, sometimes an insectoid
{
	Default { DropItem "DBZ_Saibaman", 255, 3; DropItem "DBZ_Insectoid", 255, 1; }
}

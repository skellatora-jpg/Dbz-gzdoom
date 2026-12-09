// Red Ribbon Army forces, the drone and mech, and West City civilians.

class DBZ_RRARifleman : DBZEnemy
{
	Default
	{
		DBZEnemy.Outfits "DZRF DZR5 DZR6 DZR7";
		Tag "RRA Rifleman"; Health 60; Radius 16; Height 56; Speed 8; PainChance 170;
		SeeSound "dbz/radio"; DBZEnemy.Threat 1; Obituary "%o was gunned down by an RRA Rifleman.";
		DropItem "PulseCell", 160, 10; DropItem "DBZMachinePistol", 24; DropItem "DBZZeniBag", 64;
	}
	States
	{
	Spawn: DZRF B 10 A_Look; Loop;
	See:   DZRF ABCD 4 DBZChase(true); Loop;
	Missile:
		DZRF E 10 A_FaceTarget;
		DZRF F 3 Bright A_SpawnProjectile("DBZRedPlasma", 32, 0, frandom(-3, 3));
		DZRF E 4 A_FaceTarget;
		DZRF F 3 Bright A_SpawnProjectile("DBZRedPlasma", 32, 0, frandom(-3, 3));
		DZRF E 8;
		Goto See;
	Pain:  DZRF G 3; DZRF G 3 A_Pain; Goto See;
	Death: DZRF H 4; DZRF I 4 A_Scream; DZRF J 4 A_NoBlocking; DZRF K 4; DZRF L -1; Stop;
	XDeath: TNT1 A 1 DBZGib(); Stop;
	}
}

class DBZ_RRATraitor : DBZ_RRARifleman		// Act 2 ally: fights the Frieza Force alongside Ribbon-7
{
	Default
	{
		DBZEnemy.Outfits "DZTR DZR4";
		Tag "Rebel Trooper"; Health 120; +FRIENDLY; -COUNTKILL; DBZEnemy.Threat 0;
		Obituary "%o was hit by friendly fire."; DropItem "";
	}
	States
	{
	Spawn: DZTR B 10 A_Look; Loop;
	See:   DZTR ABCD 4 DBZChase(true); Loop;
	Missile:
		DZTR E 8 A_FaceTarget;
		DZTR F 3 Bright A_SpawnProjectile("DBZCyanPlasma", 32, 0, frandom(-2, 2));
		DZTR E 4 A_FaceTarget;
		DZTR F 3 Bright A_SpawnProjectile("DBZCyanPlasma", 32, 0, frandom(-2, 2));
		DZTR E 8;
		Goto See;
	Pain:  DZTR G 3; DZTR G 3 A_Pain; Goto See;
	Death: DZTR H 4; DZTR I 4 A_Scream; DZTR J 4 A_NoBlocking; DZTR K 4; DZTR L -1; Stop;
	}
}

class DBZ_RiotTrooper : DBZEnemy		// frontal shield: shots from the front do 25%; Ki-Jab, dash or flanking break it
{
	int staggerTics;

	Default
	{
		Tag "RRA Riot Trooper"; Health 160; Radius 18; Height 58; Speed 6; PainChance 40; Mass 400;
		SeeSound "dbz/shield"; DBZEnemy.Threat 2; Obituary "%o was bashed flat by a Riot Trooper.";
		DropItem "DodonShell", 160, 8; DropItem "DBZMoraleBonus", 96; MeleeRange 64;
	}

	override int DamageMobj(Actor inflictor, Actor source, int damage, Name mod, int flags, double angle)
	{
		if (mod == 'KiJab' || mod == 'Dash')
		{
			staggerTics = 70;
			SetStateLabel("Stagger");
		}
		else if (staggerTics <= 0 && damage < 150)
		{
			Actor from = inflictor ? inflictor : source;
			if (from && abs(DeltaAngle(self.angle, AngleTo(from))) < 60)
			{
				damage = max(1, damage / 4);
				A_StartSound("dbz/shield", CHAN_BODY, CHANF_NOSTOP);
				A_SpawnParticle(0xA0E0FF, SPF_FULLBRIGHT, 8, 8, 0, cos(self.angle) * 20, sin(self.angle) * 20, 32);
			}
		}
		return Super.DamageMobj(inflictor, source, damage, mod, flags, angle);
	}

	override void Tick()
	{
		Super.Tick();
		if (staggerTics > 0) staggerTics--;
	}

	States
	{
	Spawn: DZRT B 10 A_Look; Loop;
	See:   DZRT ABCD 5 A_Chase; Loop;
	Melee:
		DZRT E 8 A_FaceTarget;
		DZRT F 6 A_CustomMeleeAttack(20, "dbz/hit");
		Goto See;
	Missile:
		DZRT E 14 A_FaceTarget;
		DZRT F 3 Bright A_SpawnProjectile("DBZRedPlasma", 30, 0, -8);
		DZRT F 3 Bright A_SpawnProjectile("DBZRedPlasma", 30, 0, 0);
		DZRT F 3 Bright A_SpawnProjectile("DBZRedPlasma", 30, 0, 8);
		DZRT E 10;
		Goto See;
	Stagger:
		DZRT G 35 A_Pain;
		DZRT G 10;
		Goto See;
	Pain:  DZRT G 4; DZRT G 4 A_Pain; Goto See;
	Death: DZRT H 5; DZRT I 5 A_Scream; DZRT J 5 A_NoBlocking; DZRT K 5; DZRT L -1; Stop;
	XDeath: TNT1 A 1 DBZGib(); Stop;
	}
}

class DBZ_ReconDrone : DBZEnemy		// hovering sniper: thin red laser telegraph, then a fast hitscan pulse
{
	Default
	{
		Tag "RRA Recon Drone"; Health 45; Radius 14; Height 24; Speed 7; PainChance 200; Mass 60;
		+FLOAT; +NOGRAVITY; +NOBLOOD; FloatSpeed 3; SeeSound "dbz/scouter"; DeathSound "dbz/explode";
		DBZEnemy.Threat 1; Obituary "%o was sniped by a Recon Drone.";
	}
	States
	{
	Spawn: DZDR A 10 A_Look; Loop;
	See:   DZDR ABCD 4 DBZChase(true); Loop;
	Missile:
		DZDR E 0 BeamChargeStart("DBZSmoke");
	Aim:
		DZDR E 1 Bright
		{
			BeamChargeTick(30, Color(0xFF3020));
			if (beamCharge >= 30) return ResolveState("Shoot");
			return ResolveState(null);
		}
		Loop;
	Shoot:
		DZDR F 6 Bright FireBeam(14, "DBZBeamSegRed", Color(0xFF3020), 14);
		DZDR E 16;
		Goto See;
	Pain:  DZDR G 4 ClearBeam(); Goto See;
	Death:
		DZDR H 6 Bright { A_Scream(); SpawnBlastFX(8); A_NoBlocking(); }
		DZDR H 4 Bright A_FadeOut(0.5);
		Stop;
	}
}

class DBZ_BattleMech : DBZEnemy		// mini-boss: micro-missile salvos, gatling sweep, staged smoking death
{
	int sweep;

	Default
	{
		Tag "RRA Battle Tank"; Health 1100; Radius 40; Height 96; Speed 7; PainChance 16; Mass 1500;
		+BOSSDEATH; +NOBLOOD; +DONTMORPH; +MISSILEMORE; Scale 0.9;
		SeeSound "dbz/pound"; PainSound "dbz/hit"; DeathSound "dbz/boomfar";
		DBZEnemy.Threat 5; Obituary "%o was shelled by an RRA Battle Tank.";
		DropItem "SpiritCore", 255, 2; DropItem "DBZAmmoCrate", 255;
	}

	States
	{
	Spawn: DZMC A 10 A_Look; Loop;
	See:   DZMC ABCD 5 { A_Chase(); if (level.time % 20 == 0) A_StartSound("dbz/pound", CHAN_BODY, 0, 0.5); WarnPlayersBoss(); } Loop;
	Missile:
		DZMC E 0 A_Jump(128, "Gatling");
		DZMC E 12 A_FaceTarget;
		DZMC N 4 Bright { for (int i = 0; i < 4; i++) A_SpawnProjectile("DBZMicroMissile", 80, i % 2 ? 24 : -24, frandom(-30, 30), CMF_AIMDIRECTION, frandom(-12, -4)); }
		DZMC E 6;
		DZMC N 4 Bright { for (int i = 0; i < 4; i++) A_SpawnProjectile("DBZMicroMissile", 80, i % 2 ? 24 : -24, frandom(-30, 30), CMF_AIMDIRECTION, frandom(-12, -4)); }
		DZMC E 12;
		Goto See;
	Gatling:
		DZMC E 16 { A_FaceTarget(); sweep = 0; A_StartSound("dbz/charge", CHAN_WEAPON); }
	GatLoop:
		DZMC F 2 Bright
		{
			A_SpawnProjectile("DBZRedPlasma", 52, 20, -36 + sweep * 3, CMF_AIMDIRECTION, PitchToTarget());
			sweep++;
			if (sweep >= 24) return ResolveState("See");
			return ResolveState(null);
		}
		Loop;
	Pain:  DZMC G 6 A_Pain; Goto See;
	Death:
		DZMC G 6 { A_Scream(); SpawnBlastFX(40); }
		DZMC G 6 SpawnBlastFX(40);
		DZMC H 6 { SpawnBlastFX(40); A_QuakeEx(3, 3, 2, 20, 0, 1024, "", QF_SCALEDOWN); }
		DZMC I 6 SpawnBlastFX(40);
		DZMC J 6 { SpawnBlastFX(40); A_NoBlocking(); }
		DZMC K 8 { A_Explode(60, 160, 0); SpawnBlastFX(10); }
		DZMC L -1 A_BossDeath;
		Stop;
	}
}

class DBZ_Civilian : DBZEnemy		// frightened West City citizen; rescuing drops a morale bonus near the player
{
	bool thanked;

	Default
	{
		DBZEnemy.Outfits "DZC1 DZC2 DZC3 DZC4";
		Tag "West City Civilian"; Health 20; Radius 14; Height 52; Speed 9; +FRIENDLY; +FRIGHTENED; -COUNTKILL;
		DBZEnemy.Threat 0; PainSound "dbz/grunt"; DeathSound "dbz/death";
	}

	override void Tick()
	{
		Super.Tick();
		if (bDestroyed) return;		// keep our random outfit through state changes
		if (!thanked && health > 0 && level.time % 8 == 0)
		{
			for (int i = 0; i < MAXPLAYERS; i++)
			{
				if (!playeringame[i] || !players[i].mo) continue;
				if (Distance3D(players[i].mo) < 96)
				{
					thanked = true;
					A_StartSound("dbz/thanks", CHAN_VOICE);
					Spawn("DBZMoraleBonus", Vec3Angle(24, AngleTo(players[i].mo), 8));
					break;
				}
			}
		}
	}

	States
	{
	Spawn: DZC1 B 10 A_Look; Loop;
	See:   DZC1 ABCD 3 A_Wander; DZC1 A 0 A_Chase; Loop;
	Missile: Goto See;
	Pain:  DZC1 G 4 A_Pain; Goto See;
	Death: DZC1 H 4; DZC1 I 4 A_Scream; DZC1 J 4 A_NoBlocking; DZC1 K 4; DZC1 L -1; Stop;
	}
}

class DBZRocket : DBZMicroMissile		// bazooka round: straight, slow, big splash
{
	Default { -SEEKERMISSILE; Speed 15; DamageFunction (20); Scale 1.1; }
	States
	{
	Spawn: DZRK A 2 Bright Spawn("DBZSmoke", pos); Loop;
	Death: DZEX A 2 Bright { A_Explode(40, 96, 0); A_QuakeEx(1, 1, 1, 8, 0, 256, "", QF_SCALEDOWN); } DZEX BCDE 3 Bright; Stop;
	}
}

class DBZ_RRABazooka : DBZ_RRARifleman		// slow, telegraphed rocket: dash sideways when you see the shoulder-mount
{
	Default
	{
		Tag "RRA Bazooka Trooper"; Health 80; Speed 7; PainChance 120; DBZEnemy.Outfits ""; DBZEnemy.Threat 2;
		Obituary "%o caught an RRA bazooka round."; DropItem "SpiritCore", 40, 1;
	}
	States
	{
	Spawn: DZBZ B 10 A_Look; Loop;
	See:   DZBZ ABCD 4 DBZChase(true); Loop;
	Missile:
		DZBZ E 20 A_FaceTarget;
		DZBZ F 6 Bright A_SpawnProjectile("DBZRocket", 40, 6, 0);
		DZBZ N 4;
		DZBZ E 24;
		Goto See;
	Pain:  DZBZ G 3; DZBZ G 3 A_Pain; Goto See;
	Death: DZBZ H 4; DZBZ I 4 A_Scream; DZBZ J 4 A_NoBlocking; DZBZ K 4; DZBZ L -1; Stop;
	XDeath: TNT1 A 1 DBZGib(); Stop;
	}
}

// RRA power-armour bosses: the Battle Jacket's missile/gatling kit worn as a suit.
class DBZ_ProtoCyborg : DBZ_BattleMech		// MAP02: guards the capsule depot and its secret
{
	Default
	{
		Tag "RRA Prototype Cyborg"; Health 1300; Radius 24; Height 76; Speed 8; Scale 0.9; DBZEnemy.Outfits "DZCB";
		Obituary "%o was flattened by the Prototype Cyborg."; DropItem "SpiritCore", 255, 1; DropItem "DBZAmmoCrate", 255;
	}
}

class DBZ_Enforcer : DBZ_BattleMech		// MAP05: Black's loyalist enforcer, sent to silence Ribbon-7
{
	Default
	{
		Tag "RRA Enforcer Commander"; Health 1800; Radius 24; Height 78; Speed 9; Scale 0.9; DBZEnemy.Outfits "DZEN";
		Obituary "%o was 're-educated' by the Enforcer Commander."; DropItem "SpiritCore", 255, 2; DropItem "DBZAmmoCrate", 255;
	}
}

class DBZ_NamekAlly : DBZ_RRATraitor		// a Namekian warrior who joins the rebellion against the invasion
{
	Default
	{
		Tag "Namekian Warrior"; Health 320; Speed 10; DBZEnemy.Outfits "DZNM"; DBZEnemy.Threat 0;
		Obituary "%o got in the way of a Namekian's ki blast.";
	}
}

class DBZ_GalacticPatrol : DBZ_RRATraitor	// Act 3 ally: Galactic Patrol officers with blasters
{
	Default
	{
		DBZEnemy.Outfits "DZGP DZGQ";
		Tag "Galactic Patrol Officer"; Health 160; Speed 9;
		Obituary "%o was stunned by a Galactic Patrol blaster.";
	}
}

class DBZ_Gunship : DBZEnemy			// RRA attack helicopter: chain-gun strafes and paired rockets, crashes in flames
{
	int burst;
	Default
	{
		Tag "RRA Attack Gunship"; Health 650; Radius 36; Height 52; Speed 8; Mass 1200; PainChance 24;
		+FLOAT; +NOGRAVITY; +NOBLOOD; +MISSILEMORE; FloatSpeed 2.5; MaxTargetRange 2400;
		SeeSound "dbz/scouter"; DeathSound "dbz/explode"; DBZEnemy.Threat 3;
		Obituary "%o was shredded by an RRA Gunship."; DropItem "DBZAmmoCrate", 255;
	}
	States
	{
	Spawn: DZHC AB 2 A_Look; Loop;
	See:   DZHC ABCD 2 DBZChase(true); Loop;
	Missile:
		DZHC E 0 A_Jump(110, "Rockets");
		DZHC E 8 A_FaceTarget;
		DZHC E 0 { burst = 8; }
	Strafe:
		DZHC F 2 Bright { A_FaceTarget(6, 6); A_SpawnProjectile("DBZRedPlasma", 18, 0, frandom(-5, 5)); }
		DZHC E 2 { burst--; if (burst > 0) return ResolveState("Strafe"); return ResolveState(null); }
		DZHC E 10;
		Goto See;
	Rockets:
		DZHC E 14 A_FaceTarget;
		DZHC F 4 Bright { A_SpawnProjectile("DBZRocket", 14, -22); A_SpawnProjectile("DBZRocket", 14, 22); }
		DZHC E 12;
		Goto See;
	Pain:  DZHC G 4; DZHC G 4 A_Pain; Goto See;
	Death:
		DZHC H 5 { A_Scream(); SpawnBlastFX(24); }
		DZHC I 5 { bNOGRAVITY = false; bFLOAT = false; SpawnBlastFX(24); }
		DZHC J 4 Bright { A_Explode(60, 160, 0); A_QuakeEx(2, 2, 2, 12, 0, 640, "", QF_SCALEDOWN); }
		DZHC K 4 Bright;
		DZHC L 10 A_NoBlocking;
		DZHC M -1;
		Stop;
	}
}

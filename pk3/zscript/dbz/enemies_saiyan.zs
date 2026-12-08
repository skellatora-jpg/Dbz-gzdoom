// Rogue Saiyans: the signature Z-Vanish blink chains, flight, and telegraphed mini-Kamehameha beams.

class DBZ_SaiyanRaider : DBZEnemy		// ground sprints <-> flight, 3-4 rapid blinks, then ki volley or lunge
{
	int blinks;

	Default
	{
		DBZEnemy.Outfits "DZSR DZY1 DZY2 DZY3 DZY4 DZY5 DZY8";
		Tag "Low-Class Saiyan Raider"; Health 170; Radius 16; Height 56; Speed 12; PainChance 90; Mass 150; Damage 4;
		SeeSound "dbz/scouter"; DBZEnemy.Threat 3;
		Obituary "%o got Z-vanished by a Saiyan Raider."; DropItem "GalickCore", 64, 10;
	}

	void RaiderChase()
	{
		DBZChase(true);
		if (!target || health <= 0) return;
		// take off when the target is above us or at random, land again after a while
		if (!bNOGRAVITY && (target.pos.z > pos.z + 64 || random(0, 255) < 3)) SetFlight(true);
		else if (bNOGRAVITY && random(0, 255) < 4) SetFlight(false);
	}

	States
	{
	Spawn: DZSR B 10 A_Look; Loop;
	See:   DZSR ABCD 3 RaiderChase(); Loop;
	Missile:
		DZSR E 0 { blinks = random(3, 4); }
	Vanish:
		DZSR B 4 { ZVanishBlink(); blinks--; }
		DZSR B 0 A_JumpIf(blinks > 0, "Vanish");
		DZSR E 0 A_Jump(96, "Lunge");
		DZSR E 6 A_FaceTarget;
		DZSR F 3 Bright A_SpawnProjectile("DBZYellowBolt", 34, 0, -6);
		DZSR F 3 Bright A_SpawnProjectile("DBZYellowBolt", 34, 0, 0);
		DZSR F 3 Bright A_SpawnProjectile("DBZYellowBolt", 34, 0, 6);
		DZSR E 8;
		Goto See;
	Lunge:
		DZSR E 6 A_FaceTarget;
		DZSR F 4 { A_SkullAttack(26); A_StartSound("dbz/dash", CHAN_VOICE); }
		DZSR F 4 LeaveAfterimage();
		Goto Lunge + 2;
	Pain:  DZSR G 3; DZSR G 3 A_Pain; Goto See;
	Death: DZSR H 0 SetFlight(false); DZSR H 4; DZSR I 4 A_Scream; DZSR J 4 A_NoBlocking; DZSR K 4; DZSR L -1; Stop;
	XDeath: TNT1 A 1 DBZGib(); Stop;
	}
}

class DBZ_SaiyanElite : DBZEnemy		// hovers, 1.2s telegraphed beam, golden enrage at 40% HP
{
	bool enraged;
	int chargeTotal;

	Default
	{
		DBZEnemy.Outfits "DZSE DZY6 DZY7";
		Tag "Saiyan Elite Commander"; Health 650; Radius 18; Height 60; Speed 9; PainChance 30; Mass 300;
		+FLOAT; +NOGRAVITY; FloatSpeed 4; SeeSound "dbz/powerup"; DBZEnemy.Threat 4;
		Obituary "%o was vaporised by a Saiyan Elite's beam."; DropItem "GalickCore", 200, 20;
	}

	override int DamageMobj(Actor inflictor, Actor source, int damage, Name mod, int flags, double angle)
	{
		int r = Super.DamageMobj(inflictor, source, damage, mod, flags, angle);
		if (!enraged && health > 0 && health < SpawnHealth() * 0.4)
		{
			enraged = true;
			A_StartSound("dbz/powerup", CHAN_VOICE);
			let a = Spawn("DBZAuraGold", pos);
			if (a) { a.master = self; a.scale = scale * 1.2; }
			Speed *= 1.4;
			A_QuakeEx(2, 2, 2, 20, 0, 768, "", QF_SCALEDOWN);
		}
		return r;
	}

	States
	{
	Spawn: DZSE B 10 A_Look; Loop;
	See:   DZSE ABCD 4 DBZChase(true); Loop;
	Missile:
		DZSE E 0 A_Jump(enraged ? 180 : 140, "Kamehameha");
		DZSE B 4 ZVanishBlink();
		DZSE B 4 ZVanishBlink();
		DZSE E 6 A_FaceTarget;
		DZSE F 4 Bright { for (int i = -1; i <= 1; i++) A_SpawnProjectile("DBZPurpleSphere", 36, 0, i * 12); }
		DZSE E 8;
		Goto See;
	Kamehameha:
		DZSE M 0 { chargeTotal = enraged ? 32 : 42; BeamChargeStart(enraged ? "DBZAuraGold" : "DBZAuraCyan"); }
	ChargeLoop:
		DZSE M 1 Bright
		{
			BeamChargeTick(chargeTotal, enraged ? Color(0xFFE060) : Color(0x80E0FF));
			if (beamCharge >= chargeTotal) return ResolveState("BeamFire");
			return ResolveState(null);
		}
		Loop;
	BeamFire:
		DZSE F 16 Bright FireBeam(enraged ? 55 : 40, enraged ? "DBZBeamSegGold" : "DBZBeamSegCyan", enraged ? Color(0xFFE060) : Color(0x80E0FF));
		DZSE E 12;
		Goto See;
	Pain:  DZSE G 4 ClearBeam(); DZSE G 4 A_Pain; Goto See;
	Death: DZSE H 0 { bNOGRAVITY = false; bFLOAT = false; } DZSE H 5; DZSE I 5 A_Scream; DZSE J 5 A_NoBlocking; DZSE K 5; DZSE L -1; Stop;
	XDeath: TNT1 A 1 { DBZGib(); SpawnBlastFX(8); } Stop;
	}
}

class DBZ_DarkDemon : DBZ_SaiyanElite		// the Demon Warlord's minions: blink, purple volleys, beams
{
	Default
	{
		Tag "Dark Demon"; Health 420; Speed 10; DBZEnemy.Outfits "DZDM"; DBZEnemy.Threat 4;
		SeeSound "dbz/pound"; Obituary "%o was dragged into the dark by a Dark Demon."; DropItem "GalickCore", 160, 10;
	}
}

// The RRA arsenal — off-center viewmodels (sprites sit bottom-right), chunky recoil via
// A_WeaponOffset + view kick + quakes, and an off-hand Ki-Jab overlay available on every weapon.

class DBZWeapon : Weapon
{
	const PSP_KIJAB = 10;

	Default
	{
		Weapon.BobStyle "InverseSmooth";
		Weapon.BobRangeX 0.8;
		Weapon.BobRangeY 0.6;
		Weapon.BobSpeed 2.2;
		Inventory.PickupSound "dbz/pickup";
	}

	action void A_Recoil(double kickx, double kicky, double viewKick = 0)
	{
		A_WeaponOffset(kickx, 32 + kicky, WOF_INTERPOLATE);
		if (viewKick != 0) A_SetPitch(pitch - viewKick, SPF_INTERPOLATE);
	}

	action void A_Settle()
	{
		A_WeaponOffset(0, 32, WOF_INTERPOLATE);
	}

	action void A_KiJabStrike()
	{
		FLineTraceData t;
		LineTrace(angle, 110, pitch, 0, player.viewz - pos.z, 0, 0, t);
		A_StartSound("dbz/kijab", CHAN_5);
		if (t.HitType == TRACE_HitActor && t.HitActor && t.HitActor.bSHOOTABLE)
		{
			let v = t.HitActor;
			v.DamageMobj(self, self, 55, 'KiJab');
			if (v && v.health > 0 && !v.bDONTTHRUST) v.Thrust(14, angle);
			A_QuakeEx(3, 3, 0, 8, 0, 64, "", QF_SCALEDOWN);
			Spawn("DBZSpark", t.HitLocation);
			let p = DBZPlayer(self);
			if (p) p.ki = min(DBZPlayer.KI_MAX, p.ki + 10);
		}
	}

	States
	{
	KiJab:
		DZKJ A 2;
		DZKJ B 2 Bright A_KiJabStrike;
		DZKJ B 3 Bright;
		DZKJ C 3;
		Stop;
	}
}

// --------------------------------------------------------------------------- 1. sidearm
class DBZBuster : DBZWeapon
{
	Default
	{
		Tag "RRA-99 Buster";
		Weapon.SlotNumber 1;
		Weapon.SelectionOrder 900;
		+WEAPON.WIMPY_WEAPON;
		+WEAPON.AMMO_OPTIONAL;
	}
	States
	{
	Spawn:  DZI2 A -1; Stop;
	Ready:  DZW1 A 1 A_WeaponReady; Loop;
	Deselect: DZW1 A 1 A_Lower(12); Loop;
	Select: DZW1 A 1 A_Raise(12); Loop;
	Fire:
		DZW1 B 1 Bright
		{
			A_FireProjectile("DBZBusterBolt", 0, false, 6, -4);
			A_StartSound("dbz/pistol", CHAN_WEAPON);
			A_Recoil(6, 8, 0.6);
		}
		DZW1 B 1 Bright;
		DZW1 A 3 A_Settle;
		DZW1 A 3 A_ReFire;
		Goto Ready;
	}
}

// --------------------------------------------------------------------------- 2. pulse carbine
class DBZKameBuster : DBZWeapon
{
	Default
	{
		Tag "Kame-Buster Pulse Carbine";
		Weapon.SlotNumber 2;
		Weapon.SelectionOrder 400;
		Weapon.AmmoType "PulseCell";
		Weapon.AmmoUse 1;
		Weapon.AmmoGive 60;
		Inventory.PickupMessage "Kame-Buster Pulse Carbine! [2]";
	}
	States
	{
	Spawn:  DZI2 A -1; Stop;
	Ready:  DZW2 A 1 A_WeaponReady; Loop;
	Deselect: DZW2 A 1 A_Lower(12); Loop;
	Select: DZW2 A 1 A_Raise(12); Loop;
	Fire:
		DZW2 B 1 Bright
		{
			A_FireProjectile("DBZPulseBolt", frandom(-1.5, 1.5), true, 7, -4, 0, frandom(-1, 1));
			A_StartSound("dbz/carbine", CHAN_WEAPON);
			A_Recoil(frandom(2, 4), 5, 0.25);
		}
		DZW2 C 1 Bright;
		DZW2 A 1 A_Settle;
		DZW2 A 0 A_ReFire;
		Goto Ready;
	}
}

// --------------------------------------------------------------------------- 3. rail-shotgun
class DBZDodon : DBZWeapon
{
	Default
	{
		Tag "RR-40 Dodon Rail-Shotgun";
		Weapon.SlotNumber 3;
		Weapon.SelectionOrder 300;
		Weapon.AmmoType "DodonShell";
		Weapon.AmmoUse 1;
		Weapon.AmmoGive 10;
		Inventory.PickupMessage "RR-40 Dodon Rail-Shotgun! [3]";
	}
	States
	{
	Spawn:  DZI3 A -1; Stop;
	Ready:  DZW3 A 1 A_WeaponReady; Loop;
	Deselect: DZW3 A 1 A_Lower(12); Loop;
	Select: DZW3 A 1 A_Raise(12); Loop;
	Fire:
		DZW3 B 2 Bright
		{
			A_FireBullets(7, 4, 10, 12, "DBZPuff", FBF_USEAMMO | FBF_NORANDOM);
			A_StartSound("dbz/shotgun", CHAN_WEAPON);
			A_Recoil(14, 18, 2.5);
			A_QuakeEx(2, 2, 0, 6, 0, 64, "", QF_SCALEDOWN);
		}
		DZW3 A 4 A_Settle;
		DZW3 C 6 A_StartSound("dbz/pump", CHAN_6);
		DZW3 A 6;
		DZW3 A 2 A_ReFire;
		Goto Ready;
	}
}

// --------------------------------------------------------------------------- 4. chargeable beam cannon
class DBZGalick : DBZWeapon
{
	int charge;

	Default
	{
		Tag "Saiyan-Killer Galick Cannon";
		Weapon.SlotNumber 4;
		Weapon.SelectionOrder 200;
		Weapon.AmmoType "GalickCore";
		Weapon.AmmoUse 10;
		Weapon.AmmoGive 40;
		Inventory.PickupMessage "Saiyan-Killer Galick Cannon! Hold fire to charge. [4]";
	}

	action void A_GalickCharge()
	{
		invoker.charge = min(invoker.charge + 1, 45);
		let psp = player.GetPSprite(PSP_WEAPON);
		if (psp) psp.frame = invoker.charge < 15 ? 1 : (invoker.charge < 30 ? 2 : 3);
		if (invoker.charge == 45 && level.time % 8 == 0) A_QuakeEx(1, 1, 0, 4, 0, 32, "", QF_SCALEDOWN);
		A_WeaponOffset(frandom(-1, 1) * invoker.charge / 30.0, 32 + frandom(-1, 1) * invoker.charge / 30.0);
	}

	action void A_GalickFire()
	{
		int dmg = 60 + invoker.charge * 7;
		A_StopSound(CHAN_WEAPON);
		A_StartSound("dbz/beam", CHAN_WEAPON);
		A_RailAttack(dmg, 6, true, 0xC070FF, 0xFFFFFF, RGF_FULLBRIGHT | RGF_SILENT, 0, "DBZPuff",
			0, 0, 0, 20, 10.0, 0, "DBZBeamSegPurple");
		A_Recoil(18, 22, 3 + invoker.charge / 15.0);
		A_QuakeEx(2 + invoker.charge / 15, 2 + invoker.charge / 15, 0, 12, 0, 64, "", QF_SCALEDOWN);
		invoker.charge = 0;
	}

	States
	{
	Spawn:  DZI4 A -1; Stop;
	Ready:  DZW4 A 1 A_WeaponReady; Loop;
	Deselect: DZW4 A 1 A_Lower(12); Loop;
	Select: DZW4 A 1 A_Raise(12); Loop;
	Fire:
		DZW4 B 1 { invoker.charge = 0; A_StartSound("dbz/charge", CHAN_WEAPON); }
	Hold:
		DZW4 B 1 Bright A_GalickCharge;
		DZW4 B 0 A_ReFire;
		DZW4 E 2 Bright A_GalickFire;
		DZW4 E 3 Bright;
		DZW4 A 10 A_Settle;
		Goto Ready;
	}
}

// --------------------------------------------------------------------------- 5. AoE launcher
class DBZSpiritLauncher : DBZWeapon
{
	Default
	{
		Tag "Captive-Core Spirit Overload";
		Weapon.SlotNumber 5;
		Weapon.SelectionOrder 100;
		Weapon.AmmoType "SpiritCore";
		Weapon.AmmoUse 1;
		Weapon.AmmoGive 3;
		+WEAPON.NOAUTOFIRE;
		Inventory.PickupMessage "Captive-Core Spirit Overload launcher! [5]";
	}
	States
	{
	Spawn:  DZI5 A -1; Stop;
	Ready:  DZW5 A 1 A_WeaponReady; Loop;
	Deselect: DZW5 A 1 A_Lower(12); Loop;
	Select: DZW5 A 1 A_Raise(12); Loop;
	Fire:
		DZW5 B 3 Bright
		{
			A_FireProjectile("DBZSpiritSphere", 0, true, 6, -6);
			A_StartSound("dbz/launcher", CHAN_WEAPON);
			A_Recoil(16, 24, 3);
			A_QuakeEx(2, 2, 0, 10, 0, 64, "", QF_SCALEDOWN);
		}
		DZW5 A 20 A_Settle;
		DZW5 A 6 A_ReFire;
		Goto Ready;
	}
}

// --------------------------------------------------------------------------- ammo
class PulseCell : Ammo
{
	Default
	{
		Tag "Pulse Cells"; Inventory.Amount 30; Inventory.MaxAmount 300;
		Ammo.BackpackAmount 30; Ammo.BackpackMaxAmount 600; Inventory.Icon "DZM1A0";
		Inventory.PickupMessage "Pulse cells.";
	}
	States { Spawn: DZM1 A -1; Stop; }
}
class DodonShell : Ammo
{
	Default
	{
		Tag "Dodon Slugs"; Inventory.Amount 8; Inventory.MaxAmount 50;
		Ammo.BackpackAmount 8; Ammo.BackpackMaxAmount 100; Inventory.Icon "DZM2A0";
		Inventory.PickupMessage "Dodon rail slugs.";
	}
	States { Spawn: DZM2 A -1; Stop; }
}
class GalickCore : Ammo
{
	Default
	{
		Tag "Galick Cores"; Inventory.Amount 30; Inventory.MaxAmount 150;
		Ammo.BackpackAmount 30; Ammo.BackpackMaxAmount 300; Inventory.Icon "DZM3A0";
		Inventory.PickupMessage "Galick energy cores.";
	}
	States { Spawn: DZM3 A -1; Stop; }
}
class SpiritCore : Ammo
{
	Default
	{
		Tag "Spirit Cores"; Inventory.Amount 2; Inventory.MaxAmount 10;
		Ammo.BackpackAmount 2; Ammo.BackpackMaxAmount 20; Inventory.Icon "DZM4A0";
		Inventory.PickupMessage "Captive spirit core. (It hums sadly.)";
	}
	States { Spawn: DZM4 A -1; Stop; }
}

// --------------------------------------------------------------------------- health / armour
class DBZMedkit : Health
{
	Default { Inventory.Amount 25; Inventory.PickupMessage "Capsule medkit (+25)."; Inventory.PickupSound "dbz/pickup"; }
	States { Spawn: DZH1 A -1; Stop; }
}

class DBZSenzu : Health
{
	Default
	{
		Inventory.Amount 100; Inventory.MaxAmount 200; +COUNTITEM; +INVENTORY.ALWAYSPICKUP;
		Inventory.PickupMessage "SENZU BEAN! Full power restored!"; Inventory.PickupSound "dbz/powerup";
	}
	override bool TryPickup(in out Actor toucher)
	{
		let p = DBZPlayer(toucher);
		if (p) p.ki = DBZPlayer.KI_MAX;
		return Super.TryPickup(toucher);
	}
	States { Spawn: DZH2 AB 8 Bright; Loop; }
}

class DBZKiCapsule : Health
{
	Default
	{
		Inventory.Amount 5; Inventory.MaxAmount 200; +INVENTORY.ALWAYSPICKUP;
		Inventory.PickupMessage "Ki capsule (+5 health, +30 ki)."; Inventory.PickupSound "dbz/pickup";
	}
	override bool TryPickup(in out Actor toucher)
	{
		let p = DBZPlayer(toucher);
		if (p) p.ki = min(DBZPlayer.KI_MAX, p.ki + 30);
		return Super.TryPickup(toucher);
	}
	States { Spawn: DZH3 AB 6 Bright; Loop; }
}

class DBZBattleVest : BasicArmorPickup
{
	Default
	{
		Armor.SaveAmount 75; Armor.SavePercent 40; Inventory.Icon "DZR1A0";
		Inventory.PickupMessage "RRA battle vest (75 armor)."; Inventory.PickupSound "dbz/pickup";
	}
	States { Spawn: DZR1 A -1; Stop; }
}

class DBZSaiyanArmor : BasicArmorPickup
{
	Default
	{
		Armor.SaveAmount 150; Armor.SavePercent 60; Inventory.Icon "DZR2A0";
		Inventory.PickupMessage "Saiyan battle armour (150 armor)!"; Inventory.PickupSound "dbz/pickup";
	}
	States { Spawn: DZR2 A -1; Stop; }
}

class DBZMoraleBonus : BasicArmorBonus
{
	Default
	{
		Armor.SaveAmount 15; Armor.SavePercent 33; Armor.MaxSaveAmount 200; +INVENTORY.ALWAYSPICKUP;
		Inventory.PickupMessage "Civilian safe! Morale boost (+15 armor)."; Inventory.PickupSound "dbz/thanks";
	}
	States { Spawn: DZH3 AB 6 Bright; Loop; }
}

// --------------------------------------------------------------------------- player projectiles
class DBZBusterBolt : Actor
{
	Default
	{
		Projectile; Radius 5; Height 6; Speed 45; DamageFunction (14);
		RenderStyle "Add"; +BRIGHT; DeathSound "dbz/hit"; Decal "PlasmaScorchLower";
	}
	States
	{
	Spawn: DZP4 AB 2 Bright; Loop;
	Death: DZSK ABC 2 Bright; Stop;
	}
}

class DBZPulseBolt : DBZBusterBolt
{
	Default { Speed 50; DamageFunction (9); Scale 0.8; }
	States { Spawn: DZP2 AB 2 Bright; Loop; }
}

class DBZPuff : Actor
{
	Default { +NOBLOCKMAP; +NOGRAVITY; +ALLOWPARTICLES; +PUFFONACTORS; RenderStyle "Add"; +BRIGHT; }
	States { Spawn: DZSK ABC 2 Bright; Stop; }
}

class DBZSpiritSphere : Actor
{
	Default
	{
		Projectile; Radius 14; Height 20; Speed 20; DamageFunction (60);
		RenderStyle "Add"; +BRIGHT; Scale 1.2; SeeSound "dbz/launcher"; DeathSound "dbz/explode";
	}
	States
	{
	Spawn: DZSP AB 3 Bright; Loop;
	Death:
		DZEX A 3 Bright
		{
			A_Explode(250, 200, 0);
			A_QuakeEx(4, 4, 2, 18, 0, 768, "", QF_SCALEDOWN);
			A_SetScale(3.0);
			for (int i = 0; i < 40; i++)
				A_SpawnParticle(0x80D8FF, SPF_FULLBRIGHT, 30, 8, 0, 0, 0, 8, frandom(-8, 8), frandom(-8, 8), frandom(0, 8), 0, 0, -0.3);
		}
		DZEX BCDE 4 Bright;
		Stop;
	}
}

// The RRA arsenal: off-center viewmodels, chunky recoil via A_WeaponOffset + view kick + quakes,
// magazines with animated reloads (R key, or automatic when empty), and an off-hand Ki-Jab on every weapon.

class DBZWeapon : Weapon
{
	const PSP_KIJAB = 10;
	int mag, magSize;
	property MagSize: magSize;

	Default
	{
		Weapon.BobStyle "InverseSmooth";
		Weapon.BobRangeX 0.8;
		Weapon.BobRangeY 0.6;
		Weapon.BobSpeed 2.2;
		Inventory.PickupSound "dbz/pickup";
		DBZWeapon.MagSize 0;
	}

	override void BeginPlay() { Super.BeginPlay(); mag = magSize; }

	action void A_Recoil(double kickx, double kicky, double viewKick = 0)
	{
		A_WeaponOffset(kickx, 32 + kicky, WOF_INTERPOLATE);
		if (viewKick != 0) A_SetPitch(pitch - viewKick, SPF_INTERPOLATE);
	}

	action void A_Settle() { A_WeaponOffset(0, 32, WOF_INTERPOLATE); }

	action void A_Ready() { A_WeaponReady(invoker.magSize > 0 && invoker.mag < invoker.magSize ? WRF_ALLOWRELOAD : 0); }

	// magazine empty: reload instead of firing
	action state A_CheckMag()
	{
		if (invoker.magSize > 0 && invoker.mag <= 0) return ResolveState("Reload");
		return ResolveState(null);
	}
	action void A_SpendMag(int n = 1) { if (invoker.magSize > 0) invoker.mag = max(0, invoker.mag - n); }
	action void A_RefillMag()
	{
		int n = invoker.magSize;
		if (invoker.Ammo1) n = min(n, invoker.Ammo1.Amount);
		invoker.mag = max(n, invoker.Ammo1 ? 0 : invoker.magSize);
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

// --------------------------------------------------------------------------- 1a. Ki Gauntlet (melee, reload = charge ki)
class DBZGauntlet : DBZWeapon
{
	Default
	{
		Tag "Ki Gauntlet"; Weapon.SlotNumber 1; Weapon.SelectionOrder 1000;
		+WEAPON.WIMPY_WEAPON; +WEAPON.AMMO_OPTIONAL; +WEAPON.MELEEWEAPON; DBZWeapon.MagSize 1;
		Inventory.PickupMessage "Ki Gauntlet! [1] Press Reload to charge ki.";
	}
	States
	{
	Spawn:  DZIG A -1; Stop;
	Ready:  DZWG A 1 A_WeaponReady(WRF_ALLOWRELOAD); Loop;
	Deselect: DZWG A 1 A_Lower(14); Loop;
	Select: DZWG A 1 A_Raise(14); Loop;
	Fire:
		DZWG A 2 A_Recoil(-6, -6);
		DZWG B 2 Bright { A_KiJabStrike(); A_Recoil(4, -10, 0.5); }
		DZWG B 3 Bright;
		DZWG C 5 A_Settle;
		DZWG A 4 A_ReFire;
		Goto Ready;
	Reload:		// power up: channel ki through both gauntlets
		DZWG R 5 A_StartSound("dbz/charge", CHAN_WEAPON);
		DZWG STU 5 Bright
		{
			let p = DBZPlayer(self);
			if (p) p.ki = min(DBZPlayer.KI_MAX, p.ki + 7);
			A_SpawnParticle(0xFFD040, SPF_FULLBRIGHT, 20, 8, 0, frandom(-16, 16), frandom(-16, 16), 4, 0, 0, frandom(1, 3));
		}
		DZWG U 0 A_JumpIf(player.cmd.buttons & BT_RELOAD, "Reload");
		DZWG A 4 A_StopSound(CHAN_WEAPON);
		Goto Ready;
	}
}

// --------------------------------------------------------------------------- 1b. sidearm
class DBZBuster : DBZWeapon
{
	Default
	{
		Tag "RRA-99 Buster"; Weapon.SlotNumber 1; Weapon.SelectionOrder 900;
		+WEAPON.WIMPY_WEAPON; +WEAPON.AMMO_OPTIONAL; DBZWeapon.MagSize 12;
	}
	States
	{
	Spawn:  DZIB A -1; Stop;
	Ready:  DZW1 A 1 A_Ready; Loop;
	Deselect: DZW1 A 1 A_Lower(12); Loop;
	Select: DZW1 A 1 A_Raise(12); Loop;
	Fire:
		DZW1 A 0 A_CheckMag;
		DZW1 B 1 Bright
		{
			A_FireProjectile("DBZBusterBolt", 0, false, 6, -4);
			A_StartSound("dbz/pistol", CHAN_WEAPON);
			A_Recoil(6, 8, 0.6);
			A_SpendMag();
		}
		DZW1 B 1 Bright;
		DZW1 C 3 A_Settle;
		DZW1 A 3 A_ReFire;
		Goto Ready;
	Reload:
		DZW1 R 5 A_StartSound("dbz/magout", CHAN_6);
		DZW1 S 6;
		DZW1 T 6 A_StartSound("dbz/magin", CHAN_6);
		DZW1 U 5 A_RefillMag;
		Goto Ready;
	}
}

// --------------------------------------------------------------------------- 2a. machine pistol
class DBZMachinePistol : DBZWeapon
{
	Default
	{
		Tag "RRA Machine Pistol"; Weapon.SlotNumber 2; Weapon.SelectionOrder 500;
		Weapon.AmmoType "PulseCell"; Weapon.AmmoUse 1; Weapon.AmmoGive 40; DBZWeapon.MagSize 30;
		Inventory.PickupMessage "RRA Machine Pistol! [2]";
	}
	States
	{
	Spawn:  DZIM A -1; Stop;
	Ready:  DZW6 A 1 A_Ready; Loop;
	Deselect: DZW6 A 1 A_Lower(14); Loop;
	Select: DZW6 A 1 A_Raise(14); Loop;
	Fire:
		DZW6 A 0 A_CheckMag;
		DZW6 B 1 Bright
		{
			A_FireBullets(2.5, 1.5, 1, 8, "DBZPuff", FBF_USEAMMO | FBF_NORANDOM);
			A_StartSound("dbz/pistol", CHAN_WEAPON);
			A_Recoil(frandom(2, 4), 4, 0.3);
			A_SpendMag();
		}
		DZW6 C 1;
		DZW6 A 1 A_Settle;
		DZW6 A 0 A_ReFire;
		Goto Ready;
	Reload:
		DZW6 R 4 A_StartSound("dbz/magout", CHAN_6);
		DZW6 S 6;
		DZW6 T 6 A_StartSound("dbz/magin", CHAN_6);
		DZW6 U 4 A_RefillMag;
		Goto Ready;
	}
}

// --------------------------------------------------------------------------- 2b. pulse carbine
class DBZKameBuster : DBZWeapon
{
	Default
	{
		Tag "Kame-Buster Pulse Carbine"; Weapon.SlotNumber 2; Weapon.SelectionOrder 400;
		Weapon.AmmoType "PulseCell"; Weapon.AmmoUse 1; Weapon.AmmoGive 60; DBZWeapon.MagSize 40;
		Inventory.PickupMessage "Kame-Buster Pulse Carbine! [2]";
	}
	States
	{
	Spawn:  DZI2 A -1; Stop;
	Ready:  DZW2 A 1 A_Ready; Loop;
	Deselect: DZW2 A 1 A_Lower(12); Loop;
	Select: DZW2 A 1 A_Raise(12); Loop;
	Fire:
		DZW2 A 0 A_CheckMag;
		DZW2 B 1 Bright
		{
			A_FireProjectile("DBZPulseBolt", frandom(-1.5, 1.5), true, 7, -4, 0, frandom(-1, 1));
			A_StartSound("dbz/carbine", CHAN_WEAPON);
			A_Recoil(frandom(2, 4), 5, 0.25);
			A_SpendMag();
		}
		DZW2 C 1 Bright;
		DZW2 A 1 A_Settle;
		DZW2 A 0 A_ReFire;
		Goto Ready;
	Reload:
		DZW2 R 5 A_StartSound("dbz/magout", CHAN_6);
		DZW2 S 7;
		DZW2 T 7 A_StartSound("dbz/magin", CHAN_6);
		DZW2 U 5 A_RefillMag;
		Goto Ready;
	}
}

// --------------------------------------------------------------------------- 3. double-barrel shotgun
class DBZDodon : DBZWeapon
{
	Default
	{
		Tag "RR-40 Dodon Shotgun"; Weapon.SlotNumber 3; Weapon.SelectionOrder 300;
		Weapon.AmmoType "DodonShell"; Weapon.AmmoUse 1; Weapon.AmmoGive 10; DBZWeapon.MagSize 2;
		Inventory.PickupMessage "RR-40 Dodon Shotgun! [3]";
	}
	States
	{
	Spawn:  DZI3 A -1; Stop;
	Ready:  DZW3 A 1 A_Ready; Loop;
	Deselect: DZW3 A 1 A_Lower(12); Loop;
	Select: DZW3 A 1 A_Raise(12); Loop;
	Fire:
		DZW3 A 0 A_CheckMag;
		DZW3 B 2 Bright
		{
			A_FireBullets(7, 4, 10, 12, "DBZPuff", FBF_USEAMMO | FBF_NORANDOM);
			A_StartSound("dbz/shotgun", CHAN_WEAPON);
			A_Recoil(14, 18, 2.5);
			A_QuakeEx(2, 2, 0, 6, 0, 64, "", QF_SCALEDOWN);
			A_SpendMag();
		}
		DZW3 C 6 A_Settle;
		DZW3 A 6;
		DZW3 A 2 A_ReFire;
		Goto Ready;
	Reload:		// break open, shells out, shells in, snap shut
		DZW3 R 5 A_StartSound("dbz/magout", CHAN_6);
		DZW3 S 7;
		DZW3 T 7 A_StartSound("dbz/magin", CHAN_6);
		DZW3 U 5 { A_RefillMag(); A_StartSound("dbz/pump", CHAN_6); }
		Goto Ready;
	}
}

// --------------------------------------------------------------------------- 4a. laser rifle
class DBZLaserRifle : DBZWeapon
{
	Default
	{
		Tag "Red Ribbon Laser Rifle"; Weapon.SlotNumber 4; Weapon.SelectionOrder 250;
		Weapon.AmmoType "GalickCore"; Weapon.AmmoUse 2; Weapon.AmmoGive 30; DBZWeapon.MagSize 8;
		Inventory.PickupMessage "Red Ribbon Laser Rifle! [4]";
	}
	States
	{
	Spawn:  DZIL A -1; Stop;
	Ready:  DZW7 A 1 A_Ready; Loop;
	Deselect: DZW7 A 1 A_Lower(12); Loop;
	Select: DZW7 A 1 A_Raise(12); Loop;
	Fire:
		DZW7 A 0 A_CheckMag;
		DZW7 B 2 Bright
		{
			A_RailAttack(75, 6, true, 0xFF3020, 0xFFFFFF, RGF_FULLBRIGHT | RGF_SILENT, 0, "DBZPuff", 0, 0, 0, 12, 6.0, 0, "DBZBeamSegRed");
			A_StartSound("dbz/blaster", CHAN_WEAPON);
			A_Recoil(8, 10, 1.2);
			A_SpendMag();
		}
		DZW7 C 8 A_Settle;
		DZW7 A 6 A_ReFire;
		Goto Ready;
	Reload:
		DZW7 R 5 A_StartSound("dbz/magout", CHAN_6);
		DZW7 S 7;
		DZW7 T 7 A_StartSound("dbz/magin", CHAN_6);
		DZW7 U 5 A_RefillMag;
		Goto Ready;
	}
}

// --------------------------------------------------------------------------- 4b. chargeable beam cannon
class DBZGalick : DBZWeapon
{
	int charge;

	Default
	{
		Tag "Saiyan-Killer Galick Cannon"; Weapon.SlotNumber 4; Weapon.SelectionOrder 200;
		Weapon.AmmoType "GalickCore"; Weapon.AmmoUse 10; Weapon.AmmoGive 40; DBZWeapon.MagSize 3;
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
		A_SpendMag();
	}

	States
	{
	Spawn:  DZI4 A -1; Stop;
	Ready:  DZW4 A 1 A_Ready; Loop;
	Deselect: DZW4 A 1 A_Lower(12); Loop;
	Select: DZW4 A 1 A_Raise(12); Loop;
	Fire:
		DZW4 A 0 A_CheckMag;
		DZW4 B 1 { invoker.charge = 0; A_StartSound("dbz/charge", CHAN_WEAPON); }
	Hold:
		DZW4 B 1 Bright A_GalickCharge;
		DZW4 B 0 A_ReFire;
		DZW4 E 2 Bright A_GalickFire;
		DZW4 E 3 Bright;
		DZW4 A 10 A_Settle;
		Goto Ready;
	Reload:		// swap the spent ki-core
		DZW4 R 6 A_StartSound("dbz/magout", CHAN_6);
		DZW4 S 8;
		DZW4 T 8 A_StartSound("dbz/magin", CHAN_6);
		DZW4 U 6 A_RefillMag;
		Goto Ready;
	}
}

// --------------------------------------------------------------------------- 5. launcher
class DBZSpiritLauncher : DBZWeapon
{
	Default
	{
		Tag "Captive-Core Spirit Launcher"; Weapon.SlotNumber 5; Weapon.SelectionOrder 100;
		Weapon.AmmoType "SpiritCore"; Weapon.AmmoUse 1; Weapon.AmmoGive 3; DBZWeapon.MagSize 1;
		+WEAPON.NOAUTOFIRE; Inventory.PickupMessage "Captive-Core Spirit Launcher! [5]";
	}
	States
	{
	Spawn:  DZI5 A -1; Stop;
	Ready:  DZW5 A 1 A_Ready; Loop;
	Deselect: DZW5 A 1 A_Lower(12); Loop;
	Select: DZW5 A 1 A_Raise(12); Loop;
	Fire:
		DZW5 A 0 A_CheckMag;
		DZW5 B 3 Bright
		{
			A_FireProjectile("DBZSpiritSphere", 0, true, 6, -6);
			A_StartSound("dbz/launcher", CHAN_WEAPON);
			A_Recoil(16, 24, 3);
			A_QuakeEx(2, 2, 0, 10, 0, 64, "", QF_SCALEDOWN);
			A_SpendMag();
		}
		DZW5 C 12 A_Settle;
		DZW5 A 0 A_JumpIf(invoker.Ammo1 && invoker.Ammo1.Amount > 0, "Reload");
		Goto Ready;
	Reload:		// load the next round into the tube
		DZW5 R 6 A_StartSound("dbz/magout", CHAN_6);
		DZW5 S 8;
		DZW5 T 8 A_StartSound("dbz/magin", CHAN_6);
		DZW5 U 6 A_RefillMag;
		Goto Ready;
	}
}

// --------------------------------------------------------------------------- 6. gatling (spin-up)
class DBZGatling : DBZWeapon
{
	Default
	{
		Tag "RR Gatling"; Weapon.SlotNumber 6; Weapon.SelectionOrder 350;
		Weapon.AmmoType "PulseCell"; Weapon.AmmoUse 1; Weapon.AmmoGive 80; DBZWeapon.MagSize 100;
		Inventory.PickupMessage "RR Gatling! [6] Hold fire to spin up.";
	}
	States
	{
	Spawn:  DZIT A -1; Stop;
	Ready:  DZW8 A 1 A_Ready; Loop;
	Deselect: DZW8 A 1 A_Lower(10); Loop;
	Select: DZW8 A 1 A_Raise(10); Loop;
	Fire:
		DZW8 A 0 A_CheckMag;
		DZW8 C 4 A_StartSound("dbz/hover", CHAN_6);
		DZW8 A 3;
		DZW8 C 2;
	Hold:
		DZW8 A 0 A_CheckMag;
		DZW8 B 1 Bright
		{
			A_FireBullets(4, 2.5, 1, 9, "DBZPuff", FBF_USEAMMO | FBF_NORANDOM);
			A_StartSound("dbz/carbine", CHAN_WEAPON);
			A_Recoil(frandom(-3, 3), frandom(4, 7), 0.15);
			A_SpendMag();
		}
		DZW8 C 1;
		DZW8 C 0 A_ReFire;
		DZW8 C 4 A_Settle;
		DZW8 A 4;
		Goto Ready;
	Reload:		// feed a new belt
		DZW8 R 6 A_StartSound("dbz/magout", CHAN_6);
		DZW8 S 8;
		DZW8 T 8 A_StartSound("dbz/magin", CHAN_6);
		DZW8 U 6 A_RefillMag;
		Goto Ready;
	}
}

// --------------------------------------------------------------------------- 7. Ki Torch (burns your ki, no ammo)
class DBZFlame : Actor
{
	Default
	{
		Projectile; +RIPPER; +BRIGHT; Radius 10; Height 12; Speed 20; DamageFunction (4);
		RenderStyle "Add"; Alpha 0.9; Scale 0.6; ReactionTime 10;
	}
	States
	{
	Spawn: DZP6 AB 2 Bright { scale *= 1.18; A_FadeOut(0.06); A_CountDown(); } Loop;
	Death: DZSK ABC 2 Bright; Stop;
	}
}

class DBZKiTorch : DBZWeapon
{
	Default
	{
		Tag "Ki Torch"; Weapon.SlotNumber 7; Weapon.SelectionOrder 450;
		+WEAPON.AMMO_OPTIONAL; Inventory.PickupMessage "Ki Torch! [7] Burns your ki instead of ammo.";
	}
	action state A_TorchFire()
	{
		let p = DBZPlayer(self);
		if (!p || p.ki < 1.5) { A_StartSound("dbz/shield", CHAN_WEAPON); return ResolveState("Vent"); }
		p.ki -= 1.5;
		for (int i = 0; i < 2; i++)
			A_FireProjectile("DBZFlame", frandom(-4, 4), false, 8, -6, 0, frandom(-3, 3));
		A_StartSound("dbz/kivent", CHAN_WEAPON, CHANF_NOSTOP);
		A_Recoil(frandom(-2, 2), frandom(2, 4), 0.05);
		return ResolveState(null);
	}
	States
	{
	Spawn:  DZIF A -1; Stop;
	Ready:  DZW9 A 1 A_WeaponReady(WRF_ALLOWRELOAD); Loop;
	Deselect: DZW9 A 1 A_Lower(12); Loop;
	Select: DZW9 A 1 A_Raise(12); Loop;
	Fire:
		DZW9 B 2 Bright A_TorchFire;
		DZW9 B 0 A_ReFire;
		DZW9 C 6 { A_StopSound(CHAN_WEAPON); A_Settle(); }
		Goto Ready;
	Reload:
	Vent:		// clear the nozzle
		DZW9 R 5;
		DZW9 S 6;
		DZW9 T 6 A_StartSound("dbz/kivent", CHAN_6);
		DZW9 U 5;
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
	States { Spawn: DZSH A -1; Stop; }
}

class DBZHeavyArmor : BasicArmorPickup
{
	Default
	{
		Armor.SaveAmount 200; Armor.SavePercent 66; Inventory.Icon "DZR3A0";
		Inventory.PickupMessage "Ribbon heavy plate armour (200 armor)!"; Inventory.PickupSound "dbz/pickup";
	}
	States { Spawn: DZR3 A -1; Stop; }
}

class DBZZeniBag : Health		// a soldier's pay: small heal, counts toward the score
{
	Default
	{
		Inventory.Amount 10; Inventory.MaxAmount 200; +INVENTORY.ALWAYSPICKUP;
		Inventory.PickupMessage "Zeni pouch (+10 health)."; Inventory.PickupSound "dbz/pickup";
	}
	override bool TryPickup(in out Actor toucher)
	{
		if (toucher.player) toucher.player.itemcount++;
		return Super.TryPickup(toucher);
	}
	States { Spawn: DZZB A -1; Stop; }
}

class DBZAmmoCrate : CustomInventory		// mech salvage: some of every ammo
{
	Default { Inventory.PickupMessage "RRA supply crate!"; Inventory.PickupSound "dbz/pickup"; }
	States
	{
	Spawn: DZAX A -1; Stop;
	Pickup:
		TNT1 A 0 { A_GiveInventory("PulseCell", 40); A_GiveInventory("DodonShell", 8); A_GiveInventory("GalickCore", 30); A_GiveInventory("SpiritCore", 1); }
		Stop;
	}
}

class DBZDragonRadar : MapRevealer
{
	Default { Inventory.PickupMessage "Dragon Radar: area map downloaded."; Inventory.PickupSound "dbz/scouter"; +COUNTITEM; }
	States { Spawn: DZRD A -1; Stop; }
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

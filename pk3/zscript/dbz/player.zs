// DBZPlayer — Boltgun-speed movement with a ki meter:
//   * Dash (default Q):   ki burst in the movement direction; light enemies are destroyed on contact.
//   * Ki-hover (hold Jump in the air): slow rise/float while ki lasts — clears fences, reaches plateaus.
//   * Ki-Jab (default F):  off-hand overlay punch on top of any weapon (see DBZWeapon).
// It also feeds the Scouter HUD: current scouter target, beam-charge warning, boss reference.

class DBZPlayer : DoomPlayer
{
	double ki;
	int dashTics, dashCooldown, jabCooldown;
	Array<Actor> dashHits;
	Actor scoutTarget;
	int scoutTime;
	int beamWarnUntil;
	Actor bossTarget;

	const KI_MAX = 100;
	const DASH_COST = 25;

	Default
	{
		Player.DisplayName "Ribbon-7";
		Player.JumpZ 10;
		Player.ForwardMove 1.2, 1.2;
		Player.SideMove 1.2, 1.2;
		Player.ViewBob 0.6;
		Player.StartItem "DBZGauntlet";
		Player.StartItem "DBZBuster";
		Player.WeaponSlot 1, "DBZGauntlet", "DBZBuster";
		Player.WeaponSlot 2, "DBZMachinePistol", "DBZKameBuster";
		Player.WeaponSlot 3, "DBZDodon";
		Player.WeaponSlot 4, "DBZLaserRifle", "DBZGalick";
		Player.WeaponSlot 5, "DBZSpiritLauncher";
		Player.WeaponSlot 6, "DBZGatling";
		Player.WeaponSlot 7, "DBZKiTorch";
	}

	override void PostBeginPlay()
	{
		Super.PostBeginPlay();
		ki = KI_MAX;
	}

	override void PlayerThink()
	{
		Super.PlayerThink();
		if (!player || health <= 0) return;

		if (player.onground)
		{
			ki = min(KI_MAX, ki + 0.6);
		}
		else if ((player.cmd.buttons & BT_JUMP) && vel.z <= 0.5 && ki > 0.5 && dashTics == 0)
		{
			vel.z = 1.2;					// gentle rise while held
			ki -= 0.9;
			if (level.time % 2 == 0)
				A_SpawnParticle(0x70E8FF, SPF_FULLBRIGHT, 16, 6, 0, frandom(-12, 12), frandom(-12, 12), 2,
					frandom(-0.4, 0.4), frandom(-0.4, 0.4), -1.6);
			if (level.time % 14 == 0) A_StartSound("dbz/hover", CHAN_7, CHANF_DEFAULT, 0.45);
		}
		else
		{
			ki = min(KI_MAX, ki + 0.15);
		}

		if (dashCooldown > 0) dashCooldown--;
		if (jabCooldown > 0) jabCooldown--;
		if (dashTics > 0) DashTick();
		if (level.time % 4 == 0) UpdateScouter();
	}

	void TryDash()
	{
		if (!player || health <= 0 || dashCooldown > 0 || ki < DASH_COST) return;
		ki -= DASH_COST;
		double fwd = player.cmd.forwardmove, side = player.cmd.sidemove;
		double a = angle;
		if (fwd != 0 || side != 0) a = angle + VectorAngle(fwd, -side);
		vel.x = cos(a) * 28;
		vel.y = sin(a) * 28;
		if (!player.onground) vel.z = max(vel.z, 2);
		dashTics = 9;
		dashCooldown = 22;
		dashHits.Clear();
		A_StartSound("dbz/dash", CHAN_BODY);
		A_QuakeEx(1, 1, 0, 6, 0, 64, "", QF_SCALEDOWN);
	}

	void DashTick()
	{
		dashTics--;
		for (int i = 0; i < 3; i++)
			A_SpawnParticle(0xA8F4FF, SPF_FULLBRIGHT, 12, 5, 0, frandom(-16, 16), frandom(-16, 16), frandom(8, 48));
		let it = BlockThingsIterator.Create(self, 80);
		while (it.Next())
		{
			let mo = it.thing;
			if (!mo || mo == self || !mo.bSHOOTABLE || !mo.bISMONSTER || mo.bFRIENDLY || mo.health <= 0) continue;
			if (Distance3D(mo) > radius + mo.radius + 28) continue;
			if (dashHits.Find(mo) != dashHits.Size()) continue;
			dashHits.Push(mo);
			int dmg = mo.SpawnHealth() <= 120 ? 160 : 40;	// Boltgun rule: light enemies pop on contact
			double ang = AngleTo(mo);
			mo.DamageMobj(self, self, dmg, 'Dash');
			if (mo && mo.health > 0) mo.Thrust(12, ang);
			A_StartSound("dbz/kijab", CHAN_WEAPON);
			A_QuakeEx(2, 2, 0, 8, 0, 64, "", QF_SCALEDOWN);
		}
	}

	void TryKiJab()
	{
		if (!player || health <= 0 || jabCooldown > 0 || !player.ReadyWeapon) return;
		let st = player.ReadyWeapon.FindState("KiJab");
		if (!st) return;
		jabCooldown = 24;
		player.SetPSprite(DBZWeapon.PSP_KIJAB, st);
	}

	void UpdateScouter()
	{
		FLineTraceData t;
		LineTrace(angle, 4096, pitch, 0, player.viewz - pos.z, 0, 0, t);
		if (t.HitType == TRACE_HitActor && t.HitActor && t.HitActor.bISMONSTER && t.HitActor.health > 0)
		{
			scoutTarget = t.HitActor;
			scoutTime = level.time;
		}
		else if (scoutTarget && (scoutTarget.health <= 0 || level.time - scoutTime > 70))
		{
			scoutTarget = null;
		}
		if (bossTarget && bossTarget.health <= 0 && level.time % 35 == 0) bossTarget = null;
	}
}

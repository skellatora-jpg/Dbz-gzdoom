// DBZEnemy — shared behaviour for every hostile and allied NPC:
//   * Boltgun feedback: white hit-flash + micro hitstop when the player lands a solid hit, gib on overkill
//   * Flight: hover bob for +FLOAT +NOGRAVITY fliers, toggleable for Saiyans that land and take off
//   * Z-Vanish: rapid short-range blinks that leave fading afterimages (+ "bzz-shhh")
//   * Telegraphed beams: charge aura + rising sound + visible aim line that locks before firing,
//     and a [! BEAM CHARGE !] warning pushed to the player's Scouter HUD

class DBZEnemy : Actor
{
	int threat;
	int flashTics;
	TranslationID savedTrans;
	double bobPhase;
	int beamCharge;
	Actor aura;
	String outfits;			// space-separated sprite names; one is picked per spawn
	SpriteID stateSpr, outfitSpr;
	bool hasOutfit;

	property Threat: threat;
	property Outfits: outfits;

	Default
	{
		Monster;
		+FLOORCLIP;
		+NOINFIGHTSPECIES;
		Scale 0.75;
		DBZEnemy.Threat 1;
		PainSound "dbz/grunt";
		DeathSound "dbz/death";
	}

	override void PostBeginPlay()
	{
		Super.PostBeginPlay();
		bobPhase = frandom(0, 360);
		if (outfits.Length())
		{
			Array<String> o;
			outfits.Split(o, " ", TOK_SKIPEMPTY);
			if (o.Size())
			{
				SpriteID pick = GetSpriteIndex(o[random(0, o.Size() - 1)]);
				stateSpr = SpawnState.sprite;
				if (pick != stateSpr) { outfitSpr = pick; hasOutfit = true; sprite = outfitSpr; }
			}
		}
	}

	override int DamageMobj(Actor inflictor, Actor source, int damage, Name mod, int flags, double angle)
	{
		int r = Super.DamageMobj(inflictor, source, damage, mod, flags, angle);
		if (r > 0 && health > 0 && source && source.player)
		{
			if (flashTics <= 0) savedTrans = translation;
			A_SetTranslation("DBZFlash");
			flashTics = 3;
			if (r >= 25 && tics > 0) tics += 3;			// hitstop: freeze the current frame a moment
		}
		return r;
	}

	override void Die(Actor source, Actor inflictor, int dmgflags, Name MeansOfDeath)
	{
		ClearBeam();
		if (flashTics > 0) { translation = savedTrans; flashTics = 0; }
		Super.Die(source, inflictor, dmgflags, MeansOfDeath);
	}

	override void Tick()
	{
		Super.Tick();
		if (bDestroyed) return;
		if (flashTics > 0 && --flashTics == 0) translation = savedTrans;
		if (hasOutfit && sprite == stateSpr) sprite = outfitSpr;		// same frames, different character art
		if (bFLOAT && bNOGRAVITY && health > 0)
			vel.z += sin(level.time * 6 + bobPhase) * 0.06;
	}

	// ---------------------------------------------------------------- movement helpers
	void DBZChase(bool strafe = false)
	{
		A_Chase();
		if (strafe && target && health > 0 && random(0, 255) < 20)
			Thrust(6, angle + (random(0, 1) ? 90 : -90));
	}

	void SetFlight(bool fly)
	{
		bFLOAT = fly;
		bNOGRAVITY = fly;
		if (fly) vel.z = 5;
	}

	// ---------------------------------------------------------------- Z-Vanish
	void LeaveAfterimage()
	{
		let ai = Spawn("DBZAfterimage", pos, NO_REPLACE);
		if (ai)
		{
			ai.sprite = sprite; ai.frame = frame; ai.angle = angle;
			ai.scale = scale; ai.translation = translation;
		}
		for (int i = 0; i < 10; i++)
			A_SpawnParticle(0xFFFFFF, SPF_FULLBRIGHT, 10, 4, 0, frandom(-12, 12), frandom(-12, 12), frandom(8, height),
				frandom(-2, 2), frandom(-2, 2), frandom(-1, 1));
	}

	bool ZVanishBlink(double minDist = 112, double maxDist = 256)
	{
		LeaveAfterimage();
		A_StartSound("dbz/vanish", CHAN_BODY);
		Vector3 old = pos;
		for (int tries = 0; tries < 14; tries++)
		{
			double a = target ? AngleTo(target) + 180 + frandom(-110, 110) : frandom(0, 360);
			double d = frandom(minDist, maxDist);
			Vector2 np = target ? target.Vec2Angle(d, a + 180) : Vec2Angle(d, a);
			if (!level.IsPointInLevel((np.x, np.y, pos.z))) continue;
			double fz = GetZAt(np.x, np.y, 0, GZF_ABSOLUTEPOS);
			double cz = GetZAt(np.x, np.y, 0, GZF_ABSOLUTEPOS | GZF_CEILING);
			double nz = fz;
			if (bNOGRAVITY) nz = clamp(fz + frandom(40, 140), fz, cz - height - 4);
			if (cz - fz < height + 8) continue;
			SetOrigin((np.x, np.y, nz), false);
			if (!TestMobjLocation() || (target && !CheckSight(target, SF_IGNOREVISIBILITY)))
			{
				SetOrigin(old, false);
				continue;
			}
			ClearInterpolation();
			if (target) A_FaceTarget();
			LeaveAfterimage();
			return true;
		}
		return false;
	}

	// ---------------------------------------------------------------- telegraphed beams
	double PitchToTarget()
	{
		if (!target) return 0;
		double eye = pos.z + height * 0.75;
		double tz = target.pos.z + target.height * 0.5;
		return -atan2(tz - eye, max(Distance2D(target), 1));
	}

	void BeamChargeStart(class<Actor> auraCls = "DBZAuraCyan")
	{
		ClearBeam();
		beamCharge = 0;
		A_StartSound("dbz/charge", CHAN_WEAPON);
		aura = Spawn(auraCls, pos);
		if (aura) { aura.master = self; aura.scale = scale * 1.1; }
		if (target) { angle = AngleTo(target); pitch = PitchToTarget(); }
	}

	void BeamChargeTick(int total, Color lineCol)
	{
		beamCharge++;
		bool locked = beamCharge > total * 0.75;	// last quarter: aim is frozen, so you can sidestep it
		if (target && !locked) { angle = AngleTo(target); pitch = PitchToTarget(); }
		for (int i = 0; i < MAXPLAYERS; i++)
		{
			if (!playeringame[i]) continue;
			let p = DBZPlayer(players[i].mo);
			if (p && Distance3D(p) < 4000) p.beamWarnUntil = level.time + 6;
		}
		if (beamCharge % 2 == 0) DrawAimLine(lineCol, locked);
	}

	void DrawAimLine(Color c, bool locked)
	{
		FLineTraceData t;
		double oz = height * 0.75;
		LineTrace(angle, 4000, pitch, 0, oz, 0, 0, t);
		Vector3 diff = t.HitLocation - (pos + (0, 0, oz));
		int steps = clamp(int(diff.Length() / 20), 2, 160);
		for (int i = 1; i <= steps; i++)
		{
			Vector3 o = diff * (double(i) / steps);
			A_SpawnParticle(c, SPF_FULLBRIGHT, locked ? 3 : 2, locked ? 4.5 : 2.5, 0, o.x, o.y, o.z + oz);
		}
	}

	void FireBeam(int damage, class<Actor> seg, Color c1, double sparsity = 8)
	{
		ClearBeam();
		A_StopSound(CHAN_WEAPON);
		A_StartSound("dbz/beam", CHAN_WEAPON);
		A_CustomRailgun(damage, 0, c1, 0xFFFFFF, RGF_FULLBRIGHT | RGF_SILENT, 0, 0, "DBZPuff",
			0, 0, 4000, 24, sparsity, 0, seg, height * 0.75 - 32);
		A_QuakeEx(2, 2, 1, 10, 0, 1024, "", QF_SCALEDOWN);
	}

	void ClearBeam()
	{
		if (aura) { aura.Destroy(); aura = null; }
		beamCharge = 0;
	}

	// ---------------------------------------------------------------- deaths
	void DBZGib(Color blood = 0xB01020)
	{
		A_StartSound("dbz/gib", CHAN_BODY);
		for (int i = 0; i < 36; i++)
			A_SpawnParticle(i % 4 == 0 ? Color(0xE8E8E0) : blood, 0, 40, frandom(4, 9), 0, frandom(-8, 8), frandom(-8, 8),
				frandom(8, height), frandom(-6, 6), frandom(-6, 6), frandom(2, 9), 0, 0, -0.6);
		Spawn("DBZPop", pos + (0, 0, height * 0.5));
		A_NoBlocking();
	}

	void SpawnBlastFX(double spread = 32)
	{
		let e = Spawn("DBZExplosion", pos + (frandom(-spread, spread), frandom(-spread, spread), frandom(8, height)));
		if (e) e.A_StartSound("dbz/explode", CHAN_AUTO);
	}

	void WarnPlayersBoss()
	{
		for (int i = 0; i < MAXPLAYERS; i++)
		{
			if (!playeringame[i]) continue;
			let p = DBZPlayer(players[i].mo);
			if (p && (CheckSight(p) || (p.bossTarget == null && Distance3D(p) < 900))) p.bossTarget = self;
		}
	}
}

// =========================================================================== FX actors
class DBZAfterimage : Actor
{
	Default { +NOINTERACTION; +NOBLOCKMAP; RenderStyle "Add"; Alpha 0.7; +BRIGHT; }
	override void Tick()
	{
		A_FadeOut(0.06);
	}
	States { Spawn: DZFL A -1; Stop; }
}

class DBZBeamSeg : Actor
{
	Default { +NOINTERACTION; +NOBLOCKMAP; RenderStyle "Add"; Alpha 0.95; +BRIGHT; Scale 1.3; }
	override void Tick()
	{
		Super.Tick();
		if (bDestroyed) return;
		A_FadeOut(0.06);
		scale *= 0.97;
	}
}
class DBZBeamSegCyan   : DBZBeamSeg { States { Spawn: DZBC AB 2 Bright; Loop; } }
class DBZBeamSegPurple : DBZBeamSeg { States { Spawn: DZBP AB 2 Bright; Loop; } }
class DBZBeamSegGold   : DBZBeamSeg { States { Spawn: DZBG AB 2 Bright; Loop; } }
class DBZBeamSegRed    : DBZBeamSeg { Default { Scale 0.7; } States { Spawn: DZBD AB 2 Bright; Loop; } }

class DBZAura : Actor
{
	Default { +NOINTERACTION; +NOBLOCKMAP; RenderStyle "Add"; Alpha 0.75; +BRIGHT; }
	override void Tick()
	{
		Super.Tick();
		if (bDestroyed) return;
		if (!master || master.health <= 0) { Destroy(); return; }
		SetOrigin(master.pos - (0, 0, 4), true);
		A_SetScale(scale.x * 1.002);
	}
}
class DBZAuraCyan : DBZAura { States { Spawn: DZAC ABC 3 Bright; Loop; } }
class DBZAuraGold : DBZAura { States { Spawn: DZAG ABC 3 Bright; Loop; } }
class DBZAuraRed  : DBZAura { States { Spawn: DZAR ABC 3 Bright; Loop; } }

class DBZExplosion : Actor
{
	Default { +NOINTERACTION; +NOBLOCKMAP; RenderStyle "Add"; +BRIGHT; Scale 1.5; }
	States { Spawn: DZEX ABCDE 3 Bright; Stop; }
}

class DBZPop : DBZExplosion
{
	Default { Scale 0.9; }
}

class DBZSpark : DBZExplosion
{
	Default { Scale 1.0; }
	States { Spawn: DZSK ABC 2 Bright; Stop; }
}

class DBZSmoke : Actor
{
	Default { +NOINTERACTION; +NOBLOCKMAP; RenderStyle "Translucent"; Alpha 0.7; }
	States { Spawn: DZSM ABC 5 { vel.z = 1; A_FadeOut(0.1); } Loop; }
}

// =========================================================================== enemy projectiles
class DBZEnemyShot : Actor
{
	Default
	{
		Projectile; Radius 6; Height 8; Speed 18; DamageFunction (6);
		RenderStyle "Add"; +BRIGHT; DeathSound "dbz/hit"; SeeSound "dbz/blaster";
	}
	States { Death: DZSK ABC 2 Bright; Stop; }
}
class DBZMagentaBlast : DBZEnemyShot { States { Spawn: DZP1 AB 2 Bright; Loop; } }
class DBZYellowBolt   : DBZEnemyShot { Default { Speed 20; DamageFunction (5); } States { Spawn: DZP2 AB 2 Bright; Loop; } }
class DBZRedPlasma    : DBZEnemyShot { Default { Speed 22; } States { Spawn: DZP6 AB 2 Bright; Loop; } }
class DBZCyanPlasma   : DBZEnemyShot { Default { Speed 24; DamageFunction (8); } States { Spawn: DZP4 AB 2 Bright; Loop; } }
class DBZPurpleSphere : DBZEnemyShot
{
	Default { Radius 10; Height 14; Speed 12; DamageFunction (22); Scale 1.2; SeeSound "dbz/charge"; }
	States { Spawn: DZP3 AB 3 Bright; Loop; }
}
class DBZShockSeg : DBZEnemyShot		// ground-pound ring segment: hug the floor, jump or dash over it
{
	Default { +FLOORHUGGER; Radius 12; Height 14; Speed 10; DamageFunction (14); SeeSound ""; Scale 0.9; }
	States { Spawn: DZSW A 2 Bright A_SpawnParticle(0xFF80E0, SPF_FULLBRIGHT, 12, 5, 0, 0, 0, 4); Loop; }
}
class DBZOrbRed  : DBZEnemyShot { Default { Speed 7; DamageFunction (9); SeeSound ""; Scale 0.8; } States { Spawn: DZOR AB 3 Bright; Loop; } }
class DBZOrbGold : DBZEnemyShot { Default { Speed 8; DamageFunction (9); SeeSound ""; Scale 0.8; } States { Spawn: DZOG AB 3 Bright; Loop; } }
class DBZSweepOrb : DBZEnemyShot		// boss horizontal sweep: knee-high ring — jump/hover over it
{
	Default { +FLOORHUGGER; Speed 9; DamageFunction (16); SeeSound ""; Scale 1.0; }
	States { Spawn: DZOG AB 2 Bright; Loop; }
}
class DBZHomingOrb : DBZEnemyShot
{
	Default { +SEEKERMISSILE; Speed 9; DamageFunction (12); SeeSound ""; }
	States { Spawn: DZOR AB 2 Bright A_SeekerMissile(2, 3); Loop; }
}
class DBZMicroMissile : DBZEnemyShot
{
	Default { +SEEKERMISSILE; Speed 14; DamageFunction (14); SeeSound "dbz/missile"; DeathSound "dbz/explode"; }
	States
	{
	Spawn: DZRK A 2 Bright { A_SeekerMissile(1, 2); Spawn("DBZSmoke", pos); } Loop;
	Death: DZEX A 2 Bright A_Explode(24, 64, 0); DZEX BCDE 3 Bright; Stop;
	}
}

// Sprite names used only through outfits must appear in some state to be registered with the engine.
class DBZSpriteRegistry : Actor
{
	States
	{
	Spawn:
		DZX1 A 0; DZX2 A 0; DZX3 A 0; DZX4 A 0; DZX5 A 0; DZX6 A 0;
		DZY1 A 0; DZY2 A 0; DZY3 A 0; DZY4 A 0; DZY5 A 0; DZY6 A 0; DZY7 A 0;
		DZK1 A 0; DZK2 A 0; DZK3 A 0; DZK4 A 0; DZC2 A 0; DZC3 A 0; DZC4 A 0;
		DZX7 A 0; DZY8 A 0; DZX9 A 0; DZGP A 0; DZGQ A 0; DZFT A 0; DZR6 A 0; DZR7 A 0;
		DZR4 A 0; DZR5 A 0; DZCB A 0; DZEN A 0; DZDM A 0; DZNM A 0;
		Stop;
	}
}

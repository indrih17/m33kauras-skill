-- On Init helper. Only for a standalone StatusBar and a public DurationObject handle.
aura_env.freezeTimer = function(bar, duration, direction)
    if not C_DurationUtil or not C_DurationUtil.CreateManualClock then return false end
    if issecretvalue(duration) or not duration or not duration.Copy then return false end
    if not bar or not bar.SetTimerDuration then return false end
    local snapshot = duration:Copy()
    if not snapshot.SetClock then return false end
    local source = C_DurationUtil.CreateManualClock()
    source:SetTime(GetTime())
    snapshot:SetClock(source)
    bar:SetTimerDuration(snapshot, Enum.StatusBarInterpolation.Immediate,
        direction or Enum.StatusBarTimerDirection.ElapsedTime)
    return true
end

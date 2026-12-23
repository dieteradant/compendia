-- Scripted controller for PCSX-Redux. STEPS = { {frames, "button" or nil, "shot name" or nil}, ... }
local B = PCSX.CONSTS.PAD.BUTTON
local pad = PCSX.SIO0.slots[1].pads[1]
local i, left, held, n = 0, 0, nil, 0
local function shot(name)
  local ss = PCSX.GPU.takeScreenShot()
  local f = io.open(OUT .. '/' .. name .. '.raw', 'wb'); f:write(tostring(ss.data)); f:close()
  print(string.format('SHOT %s %d %d %d vsync=%d pc=%08x ra=%08x', name, ss.width, ss.height, tonumber(ss.bpp), n, tonumber(PCSX.getRegisters().pc), tonumber(PCSX.getRegisters().GPR.n.ra)))
end
local function nextstep()
  while STEPS[i + 1] and STEPS[i + 1].rep do local r = table.remove(STEPS, i + 1); for k = r.rep, 1, -1 do for j = #r, 1, -1 do table.insert(STEPS, i + 1, r[j]) end end end
  if held then pad.clearOverride(B[held]); held = nil end
  local s = STEPS[i]; if s and s[3] then shot(s[3]) end
  i = i + 1; s = STEPS[i]
  if not s then print('DONE'); PCSX.quit(0); return end
  left = s[1]; if s[2] then held = s[2]; pad.setOverride(B[held]) end
end
listener = PCSX.Events.createEventListener('GPU::Vsync', function()
  n = n + 1; left = left - 1
  if left <= 0 then local ok, e = pcall(nextstep); if not ok then print('LUAERR ' .. tostring(e)); PCSX.quit(1) end end
end)

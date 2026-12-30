-- Log what a run shows: SHOWN <string number> for each new text a live op 0x30 window holds (counted, not named: the
-- two discs keep theirs at different addresses), and TASKS when the VM's task list empties or fills. For tools/tour.py.
local ram = PCSX.getMemPtr()
local function u8(a) return ram[a % 0x200000] end
local function u32(a) return u8(a) + u8(a+1)*256 + u8(a+2)*65536 + u8(a+3)*16777216 end
local function valid(a) return a >= 0x80010000 and a < 0x80200000 end
local seen, count, last = {}, 0, -1
L.on_frame(function(frame)
  if frame < 900 or frame % 2 == 1 then return end
  local task, tasks = u32(0x8018a2e4), 0
  while valid(task) and tasks < 64 do
    tasks = tasks + 1
    local w = u32(task + 0x64)
    if valid(w) and u8(task + 3) == 5 then
      local s = u32(w + 0x108c)
      if valid(s) then
        local key = s
        for i = 0, 23 do key = (key * 31 + u8(s + i)) % 4294967291 end
        if not seen[key] and u8(s) ~= 0 then
          seen[key] = true
          count = count + 1
          L.log("SHOWN " .. count .. " frame " .. frame)
        end
      end
    end
    task = u32(task + 0x70)
  end
  if (tasks == 0) ~= (last == 0) then L.log("TASKS " .. tasks .. " frame " .. frame) end
  last = tasks
end)

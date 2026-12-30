-- Log newly active op 30 windows, including dynamically positioned list fields.
local ram = PCSX.getMemPtr()
local function u8(a) return ram[a % 0x200000] end
local function u16(a) return u8(a) + u8(a+1)*256 end
local function u32(a) return u16(a) + u16(a+2)*65536 end
local function valid(a) return a >= 0x80010000 and a < 0x80200000 end
local seen = {}
L.on_frame(function(frame)
    if frame < 900 then return end
    local task = u32(0x8018a2e4)
    for i = 1, 64 do
        if not valid(task) then break end
        local w = u32(task+0x64)
        if valid(w) and u8(task+3) == 5 and valid(u32(w+0x108c)) then
            local s = string.format("BOX %d,%d %dx%d pc=%d pl=%d slot=%d", u16(w+12), u16(w+14),
                u16(w+0x1090), u16(w+0x1092), u8(w+0x10a0), u8(w+0x10a1), u8(w+0x10a3))
            if not seen[s] then
                seen[s] = true
                L.log(s .. " at " .. frame)
            end
        end
        task = u32(task+0x70)
    end
end)

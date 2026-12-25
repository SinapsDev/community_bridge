"""Offline test: Apex Banking, Apex Phone and NextGen Appearance modules.

Loads the real module files in load order against fake resources, and checks that servers
without those resources get the same banking, phone and clothing module as BASE_REF.

    uv run --offline --with lupa --python 3.12 python tests/test_apex_nextgen_modules.py
"""

import itertools
import os
import pathlib
import subprocess
import sys

import lupa

LUA = os.environ.get("LUA", "lua54")
runtime = __import__(f"lupa.{LUA}", fromlist=["LuaRuntime"]).LuaRuntime
ROOT = pathlib.Path(__file__).resolve().parents[1]
BASE_REF = os.environ.get("BASE_REF", "15e7ee1")
LATE = "lib/utility/shared/latemodules.lua"

HARNESS = r"""
local SERVER, states, provided = ...
Calls, Handlers, ClientEvents, ServerEvents, Exports = {}, {}, {}, {}, {}
Bridge = { Framework = { GetPlayerIdentifier = function(src) return src == 1 and 'CID1' or nil end } }
BridgeSharedConfig = { DebugLevel = 0 }
local function owner(name)
    if states[name] then return name end
    for res, names in pairs(provided) do
        if states[res] then for i = 1, #names do if names[i] == name then return res end end end
    end
end
function GetResourceState(name) local o = owner(name) return o and states[o] or 'missing' end
function GetNumResourceMetadata(name) local p = provided[owner(name) or ''] return p and #p or 0 end
function GetResourceMetadata(name, _, i) local p = provided[owner(name) or ''] return p and p[i + 1] or nil end
function IsDuplicityVersion() return SERVER end
function GetCurrentResourceName() return 'community_bridge' end
local now = 1000
function GetGameTimer() return now end
function Advance(ms) now = now + ms end
function AddEventHandler(name, fn) Handlers[name] = fn end
function RegisterNetEvent(name, fn) if fn then Handlers[name] = fn end end
function TriggerEvent(name, ...) ClientEvents[#ClientEvents + 1] = { name, ... } end
function TriggerServerEvent(name, ...) ServerEvents[#ServerEvents + 1] = { name, ... } end
function TriggerClientEvent(name, src, ...) ClientEvents[#ClientEvents + 1] = { name, src, ... } end
function GetPlayers() return {} end
function GetPlayerPed(src) return src end
function GetEntityModel() return 123 end
Timers = {}
function SetTimeout(ms, fn) Timers[#Timers + 1] = fn end
Citizen = { Await = function(p) while not p.done do assert(table.remove(Timers, 1), 'nothing left to wait for')() end return p.value end }
promise = { new = function() return { resolve = function(self, v) assert(not self.done, 'resolved twice') self.done, self.value = true, v end } end }
Worn = nil
Callback = { Register = function() end, Trigger = function(_, src, cb) if Worn then cb(Worn) end end }
Table, QBCore = {}, {}
function Require() return {} end
exports = setmetatable({}, { __index = function(_, res)
    return setmetatable({}, { __index = function(_, fn)
        return function(_, ...)
            if states[res] ~= 'started' then error('No such export ' .. fn .. ' in resource ' .. res) end
            Calls[#Calls + 1] = { fn, ... }
            local f = Exports[fn]
            if f then return f(...) end
        end
    end })
end, __call = function() end })
print = function() end
"""

RESOURCES = {
    "banking": ["fd_banking", "kartik-banking", "okokBanking", "qb-banking", "Renewed-Banking", "tgg-banking", "tgiann-bank", "wasabi_banking"],
    "phone": ["gksphone", "lb-phone", "okokPhone", "qb-phone", "qs-smartphone", "yseries"],
    "clothing": ["esx_skin", "fivem-appearance", "illenium-appearance", "qb-clothing", "rcore_clothing", "17mov_CharacterSystem"],
}
NEW = {"banking": "apex_banking", "phone": "apex_phone", "clothing": "nextgenfivem_appearance"}
NAME = {"banking": "Banking.GetResourceName()", "phone": "Phone.GetResourceName()", "clothing": "Clothing.GetResourceName()"}
NG_PROVIDES = ["skinchanger", "esx_skin"]
cache = {}


def git(*args):
    return subprocess.run(["git", "-C", str(ROOT), *args], capture_output=True, text=True, encoding="utf8", check=True).stdout


def sources(ref, kind, side):
    key = (ref, kind, side)
    if key not in cache:
        if ref:
            names = [n for n in git("ls-tree", "-r", "--name-only", ref, f"modules/{kind}").splitlines()]
            read = lambda n: git("show", f"{ref}:{n}")
        else:
            names = [p.relative_to(ROOT).as_posix() for p in (ROOT / "modules" / kind).rglob("*.lua")]
            read = lambda n: (ROOT / n).read_text(encoding="utf8")
        out = [(n, read(n)) for end in ("shared", side) for n in sorted(names) if n.endswith(f"/{end}.lua")]
        cache[key] = [(LATE, read(LATE))] + out
    return cache[key]


def boot(kind, states, side="server", ref=None, provided=None):
    lua = runtime(unpack_returned_tuples=True)
    states = dict(states)
    lua.execute("return ...", 0)
    lua.eval("function(src, ...) return load(src, '=harness')(...) end")(
        HARNESS, side == "server", lua.table_from(states), lua.table_from({k: lua.table_from(v) for k, v in (provided or {}).items()}))
    for name, src in sources(ref, kind, side):
        if src.startswith("\ufeff"):
            src = src[1:]
        lua.eval("function(src, name) local f = assert(load(src, '@' .. name)) return f() end")(src.replace("`mp_m_freemode_01`", "1").replace("`mp_f_freemode_01`", "2"), name)
    return lua


failures = []
passed = 0


def check(label, got, want):
    global passed
    if got == want:
        passed += 1
    else:
        failures.append(f"{label}: got {got!r}, want {want!r}")


def selected(kind, *args, **kw):
    return boot(kind, *args, **kw).eval(NAME[kind])


def test_esx_skin_conversion():
    skin = "{ torso_1 = 5, torso_2 = 2, arms = 7, tshirt_1 = 15, helmet_1 = 3, helmet_2 = 1, ears_1 = -1 }"
    dump = f"""(function() local r = Clothing.ConvertToDefault({skin}) local t = {{}}
        for id, c in pairs(r.components) do t[#t + 1] = ('c%s:%s:%s'):format(id, c.drawable, c.texture) end
        for id, p in pairs(r.props) do t[#t + 1] = ('p%s:%s:%s'):format(id, p.drawable, p.texture) end
        table.sort(t) return table.concat(t, ' ') end)()"""
    got = boot("clothing", {"esx_skin": "started"}).eval(dump)
    check("esx_skin components", "c11:5:2" in got and "c3:7:0" in got and "c8:15:0" in got, True)
    if LUA == "lua54":
        check("esx_skin same as before", got, boot("clothing", {"esx_skin": "started"}, ref=BASE_REF).eval(dump))


def test_other_servers_unchanged():
    # esx_skin/shared.lua of BASE_REF does not compile on Lua 5.5
    if LUA != "lua54":
        return
    n = 0
    for kind, res in RESOURCES.items():
        combos = [()] + [((r, s),) for r in res for s in ("started", "stopped")]
        combos += [((a, x), (b, y)) for a, b in itertools.combinations(res, 2) for x in ("started", "stopped") for y in ("started", "stopped")]
        for side in ("server", "client"):
            if kind == "banking" and side == "client":
                continue
            for combo in combos:
                old = selected(kind, combo, side=side, ref=BASE_REF)
                check(f"same {kind} {side} {combo}", selected(kind, combo, side=side), old)
                # an unused folder next to a script in use changes nothing
                if any(s == "started" for _, s in combo):
                    unused = dict(combo) | {NEW[kind]: "stopped"}
                    prov = {NEW[kind]: NG_PROVIDES} if kind == "clothing" else None
                    if kind == "clothing" and "17mov_CharacterSystem" not in dict(combo):
                        check(f"unused {kind} {side} {combo}", selected(kind, unused, side=side, provided=prov), old)
                    elif kind == "banking":
                        check(f"unused {kind} {combo}", selected(kind, unused), old)
                    elif kind == "phone":
                        check(f"unused {kind} {side} {combo}", selected(kind, unused, side=side), old)
                n += 1
    print(f"  {n} resource combinations compared with {BASE_REF}")


def test_new_resources_picked():
    for kind, res in RESOURCES.items():
        prov = {NEW[kind]: NG_PROVIDES} if kind == "clothing" else None
        for side in ("server", "client"):
            if kind == "banking" and side == "client":
                continue
            for state in ("started", "stopped"):
                check(f"alone {kind} {side} {state}", selected(kind, {NEW[kind]: state}, side=side, provided=prov), NEW[kind])
            for other in res:
                check(f"leftover {other} {side}", selected(kind, {NEW[kind]: "started", other: "stopped"}, side=side, provided=prov), NEW[kind])
                check(f"provides {other} {side}", selected(kind, {NEW[kind]: "started"}, side=side, provided={NEW[kind]: [other]}), NEW[kind])


def test_banking():
    lua = boot("banking", {"apex_banking": "started"})
    lua.execute("""
        local bal = { police = 100 }
        Exports.GetSocietyBalance = function(j) if not bal[j] then return false, 'not_found' end return bal[j] end
        Exports.AddSocietyMoney = function(j, a) if not bal[j] then return false, 'not_found' end bal[j] = bal[j] + a return bal[j] end
        Exports.RemoveSocietyMoney = function(j, a) if not bal[j] then return false, 'not_found' end
            if bal[j] < a then return false, 'no_funds' end bal[j] = bal[j] - a return bal[j] end
    """)
    check("balance", lua.eval("Banking.GetAccountMoney('police')"), 100)
    check("balance unknown", lua.eval("Banking.GetAccountMoney('nope')"), False)
    check("add", lua.eval("Banking.AddAccountMoney('police', 50, 'Fine')"), True)
    check("add reason passed", lua.eval("Calls[#Calls][4]"), "Fine")
    check("add unknown", lua.eval("Banking.AddAccountMoney('nope', 50)"), (False, "not_found"))
    check("remove too much", lua.eval("Banking.RemoveAccountMoney('police', 151)"), (False, "no_funds"))
    check("remove to zero", lua.eval("Banking.RemoveAccountMoney('police', 150)"), True)
    check("balance zero", lua.eval("Banking.GetAccountMoney('police')"), 0)
    lua = boot("banking", {"apex_banking": "stopped"})
    check("stopped balance", lua.eval("Banking.GetAccountMoney('police')"), False)
    check("stopped add", lua.eval("Banking.AddAccountMoney('police', 5)"), (False, "not_started"))
    check("stopped remove", lua.eval("Banking.RemoveAccountMoney('police', 5)"), (False, "not_started"))


def test_phone():
    lua = boot("phone", {"apex_phone": "started"})
    lua.execute("Exports.GetNumber = function(c) return c == 'CID1' and Number or nil end")
    check("no number", lua.eval("Phone.GetPlayerPhone(1)"), False)
    lua.execute("Number = '555-0101'")
    check("number", lua.eval("Phone.GetPlayerPhone(1)"), "555-0101")
    check("no player", lua.eval("Phone.GetPlayerPhone(2)"), False)
    check("mail", lua.eval("Phone.SendEmail(1, 'lspd@ls.gov', 'Fine', 'Pay up')"), True)
    check("mail args", tuple(lua.eval("(function() local c = Calls[#Calls] return { c[1], c[2], c[3].sender, c[3].subject, c[3].body } end)()").values()),
          ("SendMail", "CID1", "lspd@ls.gov", "Fine", "Pay up"))
    check("mail no player", lua.eval("Phone.SendEmail(2, 'a', 'b', 'c')"), False)
    check("bill", lua.eval("Phone.SendBill(1, 'LSPD', 350, 'Fine', 'police')"), True)
    check("bill args", tuple(lua.eval("(function() local b = Calls[#Calls][3] return { b.senderName, b.amount, b.reason, b.society } end)()").values()),
          ("LSPD", 350, "Fine", "police"))
    for bad in ("0", "-5", "nil", "'x'", "0/0"):
        lua.execute("Calls = {}")
        check(f"bill {bad}", lua.eval(f"Phone.SendBill(1, 'LSPD', {bad}, 'Fine')"), False)
        check(f"bill {bad} not sent", lua.eval("#Calls"), 0)
    check("notify", lua.eval("Phone.SendNotification(1, 'Bank', 'Paid', 'bank')"), True)
    check("notify args", tuple(lua.eval("(function() local c = Calls[#Calls] return { c[2], c[3].app, c[3].title, c[3].msg } end)()").values()), (1, "bank", "Bank", "Paid"))
    lua.execute("Exports.SendMail = function() return false end")
    check("mail refused", lua.eval("Phone.SendEmail(1, 'a', 'b', 'c')"), False)

    lua.execute("""
        Calls = {} source = 1
        local ev = Handlers['community_bridge:Server:genericEmail']
        ev(nil) ev('x') ev({}) ev({ title = {}, message = 'x' })
        Bad = #Calls
        for _ = 1, 30 do ev({ email = 'a', title = 'b', message = 'c' }) end
        Sent = #Calls
        Advance(60001) ev({ title = 'b', message = 'c' })
    """)
    check("event bad data", lua.eval("Bad"), 0)
    check("event limit", lua.eval("Sent"), 20)
    check("event after window", lua.eval("#Calls"), 21)
    lua.execute("Phone.GetResourceName = function() return 'lb-phone' end Handlers['community_bridge:Server:genericEmail']({ title = 'b', message = 'c' })")
    check("event left to the phone in use", lua.eval("#Calls"), 21)

    lua = boot("phone", {"apex_phone": "stopped"})
    for call in ("GetPlayerPhone(1)", "SendEmail(1, 'a', 'b', 'c')", "SendNotification(1, 'a', 'b')", "SendBill(1, 'a', 5, 'b')"):
        check(f"stopped {call}", lua.eval(f"Phone.{call}"), False)
    lua = boot("phone", {"lb-phone": "started"})
    check("other phone bill", lua.eval("(Phone.SendBill(1, 'a', 5, 'b'))"), False)
    lua = boot("phone", {"apex_phone": "started"}, side="client")
    check("client mail", lua.eval("Phone.SendEmail('a', 'b', 'c')"), True)
    check("client mail event", lua.eval("ServerEvents[1][1]"), "community_bridge:Server:genericEmail")


def test_clothing():
    ng = dict(states={NEW["clothing"]: "started"}, provided={NEW["clothing"]: NG_PROVIDES})
    lua = boot("clothing", **ng)
    lua.execute("""
        Uniform = { components = { { component_id = 11, drawable = 55, texture = 1 } }, props = { { prop_id = 0, drawable = 46, texture = 0 } } }
        Saved = nil
        Exports.getCharacterSkin = function() return Saved end
        Exports.AppearanceSaveFor = function(_, look) SavedLook = look return not Refuse end
    """)
    check("no answer", lua.eval("Clothing.GetAppearance(1)"), None)
    check("set without answer", lua.eval("Clothing.SetAppearance(1, Uniform)"), None)
    lua.execute("Worn = { model = 1, components = { { component_id = 11, drawable = 3, texture = 0 } }, props = { { prop_id = 0, drawable = -1, texture = -1 } } } Civ = Worn")
    check("get", lua.eval("Clothing.GetAppearance(1).components[1].drawable"), 3)
    check("set", lua.eval("Clothing.SetAppearance(1, Uniform) ~= nil"), True)
    check("set sent", lua.eval("ClientEvents[#ClientEvents][1] == 'community_bridge:client:SetAppearance' and ClientEvents[#ClientEvents][3] == Uniform"), True)
    lua.execute("Worn = Uniform")
    check("second set keeps backup", lua.eval("Clothing.SetAppearance(1, Uniform).backup == Civ"), True)
    check("full data", lua.eval("Clothing.GetAppearance(1, true).backup == Civ"), True)
    check("revert", lua.eval("Clothing.Revert(1) ~= nil and ClientEvents[#ClientEvents][3] == Civ"), True)
    check("revert twice", lua.eval("Clothing.Revert(1)"), None)
    check("nothing saved", lua.eval("SavedLook"), None)
    check("save without look", lua.eval("Clothing.SetAppearance(1, Uniform, false, true).saved"), False)
    lua.execute("Saved = { model = 'mp_m_freemode_01', components = { [11] = { collection = 'x', drawable = 1, texture = 0 }, ['4'] = { drawable = 7 } }, props = {}, eyeColor = 3 }")
    check("save", lua.eval("Clothing.SetAppearance(1, Uniform, false, true).saved"), True)
    check("save merges", lua.eval("SavedLook.components[11].drawable == 55 and SavedLook.components[11].collection == nil and SavedLook.components['4'].drawable == 7 and SavedLook.props[0].drawable == 46 and SavedLook.eyeColor == 3"), True)
    lua.execute("Refuse = true")
    check("save refused", lua.eval("Clothing.SetAppearance(1, Uniform, false, true).saved"), False)
    check("bad data", lua.eval("Clothing.SetAppearance(1, nil)"), None)
    lua.execute("Handlers['community_bridge:Server:OnPlayerUnload'](1)")
    check("cleared", lua.eval("next(Clothing.Players)"), None)

    lua = boot("clothing", side="client", **ng)
    lua.execute("""
        Clothing.SetAppearance(9, {
            components = { a = { component_id = 11, drawable = '55' }, b = { component_id = 1, drawable = -1 } },
            props = { { prop_id = 0, drawable = -1 }, { prop_id = 12, drawable = -1 } } })
    """)
    check("client components", lua.eval("Calls[1][1] == 'setPedComponents' and #Calls[1][3] == 1 and Calls[1][3][1].drawable == 55 and Calls[1][3][1].texture == 0"), True)
    check("client props", lua.eval("Calls[2][1] == 'setPedProps' and #Calls[2][3] == 1 and Calls[2][3][1].drawable == -1"), True)
    check("client nil look", lua.eval("Clothing.SetAppearance(9, nil)"), False)
    lua.execute("Clothing.OpenMenu()")
    check("client menu", lua.eval("ClientEvents[1][1]"), "nextgenfivem_appearance:openClothingMenu")


for name, fn in list(globals().items()):
    if name.startswith("test_"):
        print(name)
        fn()
print(f"{passed} passed, {len(failures)} failed ({LUA})")
for f in failures[:40]:
    print("  FAIL", f)
sys.exit(1 if failures else 0)

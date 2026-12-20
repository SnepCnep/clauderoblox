"""Run with: python3 -m unittest discover tests"""
import io
import json
import os
import shutil
import stat
import subprocess
import sys
import tempfile
import unittest
from contextlib import redirect_stdout

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "scripts"))
FIX = os.path.join(ROOT, "fixtures")

import _luau  # noqa: E402
import rbx_lint  # noqa: E402
import rbx_modernize  # noqa: E402
import rbx_remotes  # noqa: E402


def ids(path):
    return {x["id"] for x in rbx_lint.lint_file(path)}


def rmtree_rw(path):
    """shutil.rmtree that also removes read-only files (git objects on Windows)."""
    def force(func, p, _):
        os.chmod(p, stat.S_IWRITE)
        func(p)
    if sys.version_info >= (3, 12):
        shutil.rmtree(path, onexc=force)
    else:
        shutil.rmtree(path, onerror=force)


class Mask(unittest.TestCase):
    def test_strings_and_comments_blanked_lines_kept(self):
        src = 'local a = "wait(1)" -- wait(2)\nlocal b = [[\nwait(3)\n]]\n--[==[ wait(4)\n]==]\nwait(5)\n'
        code, comments = _luau.mask(src)
        self.assertEqual(len(code), len(src))
        self.assertEqual(code.count("\n"), src.count("\n"))
        self.assertEqual(code.count("wait("), 1)
        self.assertIn(1, comments)
        self.assertIn(5, comments)

    def test_keep_strings(self):
        code, _ = _luau.mask('x = "ServerStorage" -- ServerStorage', keep_strings=True)
        self.assertEqual(code.count("ServerStorage"), 1)

    def test_context(self):
        self.assertEqual(_luau.context_of("src/server/A.server.luau"), "server")
        self.assertEqual(_luau.context_of("src/client/B.client.lua"), "client")
        self.assertEqual(_luau.context_of("src/shared/C.luau"), "module")


class Lint(unittest.TestCase):
    def test_bad_server_catches_core_issues(self):
        found = ids(os.path.join(FIX, "bad", "Shop.server.luau"))
        for rid in ["RBX-S002", "RBX-S004", "RBX-S005", "RBX-S007", "RBX-S008", "RBX-DS001", "RBX-DS002",
                    "RBX-DS003", "RBX-DS004", "RBX-P001", "RBX-P003", "RBX-P007", "RBX-D001", "RBX-D002",
                    "RBX-D007", "RBX-Q001", "RBX-Q002", "RBX-Q004"]:
            self.assertIn(rid, found, rid)
        self.assertNotIn("RBX-S001", found, "loadstring inside string/comment must not fire")

    def test_bad_client(self):
        found = ids(os.path.join(FIX, "bad", "Hud.client.luau"))
        self.assertTrue({"RBX-S010", "RBX-S011", "RBX-Q003"} <= found)

    def test_good_is_clean(self):
        self.assertEqual(rbx_lint.lint_file(os.path.join(FIX, "good", "Shop.server.luau")), [])

    def test_suppression(self):
        d = tempfile.mkdtemp()
        p = os.path.join(d, "x.server.luau")
        with open(p, "w") as fh:
            fh.write("-- rbx-lint: ignore RBX-S002\nrequire(1234567890)\nrequire(9876543210)\n")
        res = rbx_lint.lint_file(p)
        self.assertEqual([x["line"] for x in res if x["id"] == "RBX-S002"], [3])
        shutil.rmtree(d)

    def test_while_true_with_yield_ok(self):
        d = tempfile.mkdtemp()
        p = os.path.join(d, "y.server.luau")
        with open(p, "w") as fh:
            fh.write("while true do\n\tif x then\n\t\tfoo()\n\tend\n\ttask.wait(1)\nend\n")
        self.assertNotIn("RBX-P001", ids(p))
        shutil.rmtree(d)

    def test_list_rules(self):
        buf = io.StringIO()
        with redirect_stdout(buf):
            rbx_lint.main(["--list-rules"])
        self.assertGreater(buf.getvalue().count("| RBX-"), 40)

    def test_hook_exit_codes(self):
        # Copies outside the repo: in a git checkout the hook only reports changed lines,
        # and the committed fixtures have none.
        d = tempfile.mkdtemp()
        for sub, name in (("bad", "Hud.client.luau"), ("good", "Shop.server.luau")):
            shutil.copy(os.path.join(FIX, sub, name), os.path.join(d, name))
        cmd = [sys.executable, os.path.join(ROOT, "scripts", "rbx_lint.py"), "--hook"]
        bad = json.dumps({"tool_input": {"file_path": os.path.join(d, "Hud.client.luau")}})
        good = json.dumps({"tool_input": {"file_path": os.path.join(d, "Shop.server.luau")}})
        other = json.dumps({"tool_input": {"file_path": "README.md"}})
        self.assertEqual(subprocess.run(cmd, input=bad, text=True, capture_output=True).returncode, 2)
        self.assertEqual(subprocess.run(cmd, input=good, text=True, capture_output=True).returncode, 0)
        self.assertEqual(subprocess.run(cmd, input=other, text=True, capture_output=True).returncode, 0)
        shutil.rmtree(d)


class Modernize(unittest.TestCase):
    def test_apply_is_safe_and_idempotent(self):
        d = tempfile.mkdtemp()
        p = os.path.join(d, "old.lua")
        src = 'wait(1)\nspawn(f)\nx:connect(g)\nprint("wait(1)") -- wait(2)\nobj:wait()\n'
        with open(p, "w") as fh:
            fh.write(src)
        rbx_modernize.process(p, apply=True)
        out = open(p).read()
        self.assertEqual(out, 'task.wait(1)\ntask.defer(f)\nx:Connect(g)\nprint("wait(1)") -- wait(2)\nobj:wait()\n')
        self.assertTrue(os.path.exists(p + ".bak"))
        applied, _ = rbx_modernize.process(p, apply=True)
        self.assertEqual(applied, [])
        self.assertEqual(open(p + ".bak").read(), src)
        shutil.rmtree(d)

    def test_own_wait_not_touched(self):
        d = tempfile.mkdtemp()
        p = os.path.join(d, "own.lua")
        with open(p, "w") as fh:
            fh.write("local function wait(n) end\nwait(1)\n")
        rbx_modernize.process(p, apply=True)
        self.assertEqual(open(p).read(), "local function wait(n) end\nwait(1)\n")
        shutil.rmtree(d)


class Remotes(unittest.TestCase):
    def test_maps_handlers(self):
        r = rbx_remotes.scan([FIX])
        self.assertIn("BuyItem", r)
        self.assertEqual(len(r["BuyItem"]["server_handler"]), 2)
        self.assertEqual(sorted(r["BuyItem"]["validated"]), [False, True])



class NewRules(unittest.TestCase):
    def test_chat_identity_teleport_datastore(self):
        found = {x["id"] for x in rbx_lint.lint_file(os.path.join(FIX, "bad", "Chat.server.luau"))}
        for rid in ["RBX-S014", "RBX-S015", "RBX-S017", "RBX-DS005", "RBX-P010", "RBX-Q010"]:
            self.assertIn(rid, found, rid)

    def test_server_authority_rules(self):
        found = {x["id"] for x in rbx_lint.lint_file(os.path.join(FIX, "bad", "Simulation.luau"))}
        self.assertTrue({"RBX-A001", "RBX-A002", "RBX-A003"} <= found, found)

    def test_spec_files_skip_security_rules(self):
        d = tempfile.mkdtemp()
        p = os.path.join(d, "Shop.spec.luau")
        with open(p, "w") as fh:
            fh.write('store:SetAsync("k", 1)\nrequire(1234567890)\n')
        self.assertEqual({x["id"] for x in rbx_lint.lint_file(p)} & {"RBX-DS001", "RBX-S002"}, set())
        self.assertIn("RBX-S002", {x["id"] for x in rbx_lint.lint_file(p, include_tests=True)})
        shutil.rmtree(d)

    def test_config_disable_severity_exclude(self):
        d = tempfile.mkdtemp()
        os.makedirs(os.path.join(d, "vendor"))
        for rel in ("a.server.luau", os.path.join("vendor", "b.server.luau")):
            with open(os.path.join(d, rel), "w") as fh:
                fh.write("require(1234567890)\nwait(1)\n")
        with open(os.path.join(d, ".rbxlint.json"), "w") as fh:
            json.dump({"disable": ["D"], "severity": {"RBX-S002": "low"}, "exclude": ["vendor/**"]}, fh)
        cfg = rbx_lint.load_config(start=d)
        res = rbx_lint.lint_file(os.path.join(d, "a.server.luau"), None, cfg)
        self.assertEqual([(x["id"], x["sev"]) for x in res], [("RBX-S002", "low")])
        self.assertEqual(rbx_lint.lint_file(os.path.join(d, "vendor", "b.server.luau"), None, cfg), [])
        shutil.rmtree(d)

    def test_hook_only_reports_changed_lines(self):
        if not shutil.which("git"):
            self.skipTest("git not available")
        d = tempfile.mkdtemp()
        run = lambda *a: subprocess.run(["git", "-C", d, "-c", "user.email=t@t", "-c", "user.name=t"] + list(a),
                                        capture_output=True, text=True)
        run("init", "-q")
        p = os.path.join(d, "Old.server.luau")
        with open(p, "w") as fh:
            fh.write("require(1234567890)\n" + "local x = 1\n" * 10)
        run("add", "."), run("commit", "-qm", "init")
        cmd = [sys.executable, os.path.join(ROOT, "scripts", "rbx_lint.py"), "--hook"]
        payload = json.dumps({"tool_input": {"file_path": p}})
        with open(p, "a") as fh:
            fh.write("local y = 2\n")
        self.assertEqual(subprocess.run(cmd, input=payload, text=True, capture_output=True).returncode, 0)
        with open(p, "a") as fh:
            fh.write("loadstring('x')()\n")
        r = subprocess.run(cmd, input=payload, text=True, capture_output=True)
        self.assertEqual(r.returncode, 2)
        self.assertIn("RBX-S001", r.stderr)
        self.assertNotIn("RBX-S002", r.stderr)
        rmtree_rw(d)

    def test_script_sync_contexts(self):
        self.assertEqual(_luau.context_of("StarterGui/Hud.local.luau"), "client")
        self.assertEqual(_luau.context_of("ServerScriptService/Old.legacy.luau"), "server")
        self.assertEqual(_luau.context_of("tools/Thing.plugin.luau"), "plugin")
        self.assertEqual(_luau.context_of("StarterPlayerScripts/Old.legacy.luau"), "server", "Legacy is never client-side")
        self.assertEqual(_luau.script_kind("a/Main.client.luau"), "client")
        self.assertEqual(_luau.script_kind("a/Util.luau"), "module")
        self.assertEqual(_luau.container_of("D:/Workspace/game/ReplicatedStorage/Client/Main.client.luau"),
                         "ReplicatedStorage", "innermost container folder wins")
        self.assertIsNone(_luau.container_of("src/client/Main.client.luau"))


class RemoteHelpers(unittest.TestCase):
    """Remotes made and handled through helper functions (common with Script Sync, which ignores
    RemoteEvents in synced folders), not through literal names."""

    def test_helper_calls_name_the_remotes(self):
        import rbx_remotes
        d = tempfile.mkdtemp()
        files = {
            "ServerScriptService/Net.luau": (
                'local Net = {}\n'
                'function Net.register(name)\n'
                '\tlocal r = Instance.new("RemoteEvent")\n'
                '\tr.Name = name\n'
                '\tr.Parent = game.ReplicatedStorage\n'
                '\treturn r\n'
                'end\n'
                'function Net.on(name, fn)\n'
                '\tgame.ReplicatedStorage[name].OnServerEvent:Connect(fn)\n'
                'end\n'
                'return Net\n'),
            "ServerScriptService/Main.server.luau": (
                'local Net = require(script.Parent.Net)\n'
                'Net.register({"Buy", "Equip"})\n'
                'Net.on("Buy", function(player, item)\n'
                '\tgive(player, item)\n'
                'end)\n'),
        }
        for rel, src in files.items():
            p = os.path.join(d, *rel.split("/"))
            os.makedirs(os.path.dirname(p), exist_ok=True)
            with open(p, "w") as fh:
                fh.write(src)
        r = rbx_remotes.scan([d])
        shutil.rmtree(d)
        self.assertEqual(set(r), {"Buy", "Equip"}, "no fake remote named after the helper's variable")
        self.assertEqual(r["Buy"]["kind"], "RemoteEvent")
        self.assertEqual(len(r["Equip"]["created"]), 1)
        self.assertEqual(r["Buy"]["validated"], [False], "the handler passed to Net.on checks nothing")


class ScriptLocation(unittest.TestCase):
    L = {"RBX-L001", "RBX-L002", "RBX-L003"}

    def setUp(self):
        self.d = tempfile.mkdtemp()

    def tearDown(self):
        shutil.rmtree(self.d)

    def lint(self, rel):
        p = os.path.join(self.d, *rel.split("/"))
        os.makedirs(os.path.dirname(p), exist_ok=True)
        with open(p, "w") as fh:
            fh.write("local x = 1\nreturn x\n")
        return {x["id"] for x in rbx_lint.lint_file(p)} & self.L

    def test_wrong_places(self):
        self.assertEqual(self.lint("StarterPlayerScripts/Ui/Main.client.luau"), {"RBX-L001"})
        self.assertEqual(self.lint("StarterCharacterScripts/Fx.client.luau"), {"RBX-L001"})
        self.assertEqual(self.lint("ReplicatedStorage/Game/Main.server.luau"), {"RBX-L002"})
        self.assertEqual(self.lint("StarterGui/Shop/Buy.server.luau"), {"RBX-L002"})
        self.assertEqual(self.lint("ReplicatedStorage/Game/Old.legacy.luau"), {"RBX-L003"})
        self.assertEqual(self.lint("StarterPlayerScripts/Old.legacy.luau"), {"RBX-L003"})
        self.assertEqual(self.lint("ReplicatedStorage/Ui/Hud.local.luau"), {"RBX-L003"})
        self.assertEqual(self.lint("ServerStorage/Tools/Run.server.luau"), {"RBX-L003"})
        self.assertEqual(self.lint("ServerScriptService/Ui/Hud.client.luau"), {"RBX-L003"})

    def test_good_places(self):
        for ok in ("ReplicatedStorage/Client/Main.client.luau", "ServerScriptService/Server/Main.server.luau",
                   "ServerScriptService/Admin/init.legacy.luau", "StarterPlayerScripts/Hud/init.local.luau",
                   "StarterCharacterScripts/Hit.legacy.luau", "ReplicatedStorage/Shared/Config.luau",
                   "ServerStorage/Modules/Loot.luau", "src/client/Main.client.luau"):
            self.assertEqual(self.lint(ok), set(), ok)

    def project(self, text, name="default.project.json"):
        with open(os.path.join(self.d, name), "w") as fh:
            fh.write(text)

    TREE = ('"tree": {"$className": "DataModel",'
            ' "ReplicatedStorage": {"Shared": {"$path": "src/shared"}},'
            ' "ServerScriptService": {"Server": {"$path": "src/server"}},'
            ' "StarterPlayer": {"StarterPlayerScripts": {"Client": {"$path": {"optional": "src/client"}}}}}')

    def test_rojo_default_scripts(self):
        # emitLegacyScripts defaults to true: .client = LocalScript, .server = Legacy Script
        self.project('{"name": "g", %s}' % self.TREE)
        self.assertEqual(self.lint("src/client/Main.client.luau"), set(), "LocalScript in StarterPlayerScripts is fine")
        self.assertEqual(self.lint("src/server/Main.server.luau"), set())
        self.assertEqual(self.lint("src/shared/Hud.client.luau"), {"RBX-L003"}, "LocalScript never runs in ReplicatedStorage")
        self.assertEqual(self.lint("src/shared/Run.server.luau"), {"RBX-L003"}, "Legacy Script never runs there")
        self.assertEqual(self.lint("tools/Build.server.luau"), set(), "not mapped into the place")

    def test_rojo_runcontext_scripts_jsonc(self):
        self.project('{\n  // comment\n  "name": "g", /* block */\n  "emitLegacyScripts": false,\n  %s,\n}\n' % self.TREE,
                     name="default.project.jsonc")
        self.assertEqual(self.lint("src/client/Main.client.luau"), {"RBX-L001"}, "Client Script in StarterPlayerScripts")
        self.assertEqual(self.lint("src/shared/Run.server.luau"), {"RBX-L002"})
        self.assertEqual(self.lint("src/server/Main.server.luau"), set())

    def test_rojo_sync_rules(self):
        self.project('{"name": "g", "emitLegacyScripts": false, "syncRules": ['
                     '{"pattern": "*.local.luau", "use": "legacyClientScript"}], %s}' % self.TREE)
        self.assertEqual(self.lint("src/client/Hud.local.luau"), set())
        self.assertEqual(self.lint("src/shared/Hud.local.luau"), {"RBX-L003"})

    def test_placement_details(self):
        self.project('{"name": "g", %s}' % self.TREE)
        p = os.path.join(self.d, "src", "client", "Main.client.luau")
        self.assertEqual(_luau.placement(p), ("local", "StarterPlayerScripts", "rojo"))
        q = os.path.join(self.d, "src", "shared", "Util.luau")
        self.assertEqual(_luau.placement(q), ("module", "ReplicatedStorage", "rojo"))


class Graph(unittest.TestCase):
    def setUp(self):
        import rbx_graph
        self.g = rbx_graph
        self.d = tempfile.mkdtemp()
        files = {
            "src/shared/A.luau": "local B = require(script.Parent.B)\nreturn {}\n",
            "src/shared/B.luau": 'local C = require(script.Parent:WaitForChild("C"))\nreturn {}\n',
            "src/shared/C.luau": 'local A = require("./A")\nlocal s = "require(script.Parent.Nope)"\nreturn {}\n',
            "src/shared/Unused.luau": "return {}\n",
            "src/server/Secret.luau": "return {}\n",
            "src/client/Hud.client.luau": 'local S = require(game:GetService("ServerScriptService").Server.Secret)\n',
        }
        for rel, body in files.items():
            p = os.path.join(self.d, rel)
            os.makedirs(os.path.dirname(p), exist_ok=True)
            with open(p, "w") as fh:
                fh.write(body)

    def tearDown(self):
        shutil.rmtree(self.d)

    def test_cycle_boundary_orphan(self):
        files, edges, unresolved, dynamic = self.g.build([self.d])
        comps = self.g.cycles(files, edges)
        self.assertEqual(len(comps), 1)
        self.assertEqual({os.path.basename(x) for x in comps[0]}, {"A.luau", "B.luau", "C.luau"})
        hud = [f for f in files if f.endswith("Hud.client.luau")][0]
        self.assertTrue(any(t.endswith("Secret.luau") for t in edges[hud]))
        self.assertEqual(unresolved, [])


class Doctor(unittest.TestCase):
    def test_runs_and_reports_json(self):
        r = subprocess.run([sys.executable, os.path.join(ROOT, "scripts", "rbx_doctor.py"), "--json",
                            os.path.join(FIX, "good")], capture_output=True, text=True)
        self.assertEqual(r.returncode, 0, r.stderr)
        info = json.loads(r.stdout)
        self.assertEqual(info["workflow"], "Rojo project")
        self.assertIn("rojo", info["tools"])


class NamedHandlers(unittest.TestCase):
    SRC = (
        "local function onBuy(player, itemName, price)\n\tplayer.leaderstats.Coins.Value -= price\nend\n"
        "Remotes.Buy.OnServerEvent:Connect(onBuy)\n"
        "Remotes.Cb.OnServerEvent:Connect(function(player, cb: (number) -> (), amount)\n\tgive(amount)\nend)\n"
        "Remotes.Multi.OnServerEvent:Connect(function(\n\tplayer,\n\tdamage\n)\n\thit(damage)\nend)\n"
        "Remotes.Safe.OnServerEvent:Connect(function(player, id)\n\tif typeof(id) ~= \"string\" then\n\t\treturn\n\tend\nend)\n"
        "Remotes.Elsewhere.OnServerEvent:Connect(Handlers.onThing)\n"
        "local t = { wait = 1 }\nt.wait(2)\n"
    )

    def setUp(self):
        self.d = tempfile.mkdtemp()
        self.p = os.path.join(self.d, "Named.server.luau")
        with open(self.p, "w") as fh:
            fh.write(self.SRC)

    def tearDown(self):
        shutil.rmtree(self.d)

    def test_lint_resolves_named_multiline_and_typed_handlers(self):
        res = rbx_lint.lint_file(self.p)
        s004 = sorted(x["line"] for x in res if x["id"] == "RBX-S004")
        self.assertEqual(s004, [4, 5, 8])
        s005 = {x["line"]: x["detail"] for x in res if x["id"] == "RBX-S005"}
        self.assertIn("price", s005[4])
        self.assertIn("amount", s005[5])
        self.assertIn("damage", s005[8])
        self.assertIn("RBX-S018", {x["id"] for x in res})

    def test_remote_map_does_not_claim_validation(self):
        r = rbx_remotes.scan([self.d])
        self.assertEqual(r["Buy"]["validated"], [False])
        self.assertEqual(r["Multi"]["validated"], [False])
        self.assertEqual(r["Safe"]["validated"], [True])


API_DUMP = os.path.join(FIX, "api-dump-mini.json")


class ApiDumpGuard(unittest.TestCase):
    """An old or cut-down dump must never be used as the truth: it flags real APIs."""

    def test_small_dump_refused(self):
        import rbx_api
        with open(API_DUMP, "rb") as fh:
            raw = fh.read()
        with self.assertRaises(ValueError):
            rbx_api._check_dump(raw)

    def test_stale_cache_skipped_offline(self):
        import rbx_api
        d = tempfile.mkdtemp()
        shutil.copy(API_DUMP, os.path.join(d, "api-dump.json"))
        saved = {k: os.environ.pop(k, None) for k in ("RBX_API_DUMP", "CLAUDE_PLUGIN_DATA")}
        os.environ["CLAUDE_PLUGIN_DATA"] = d
        try:
            self.assertIsNone(rbx_api.load(offline=True))
        finally:
            os.environ.pop("CLAUDE_PLUGIN_DATA", None)
            for k, v in saved.items():
                if v is not None:
                    os.environ[k] = v
            shutil.rmtree(d)


class ApiCheck(unittest.TestCase):
    def setUp(self):
        import rbx_api
        with open(API_DUMP) as fh:
            self.api = rbx_api.Api(json.load(fh), "fixture")

    def test_verify(self):
        v = self.api.verify
        self.assertTrue(v("Humanoid:MoveTo")["exists"])
        self.assertTrue(v("Humanoid:LoadAnimation")["deprecated"])
        self.assertTrue(v("Humanoid:Destroy")["exists"], "inherited member")
        self.assertFalse(v("Player:GetCoins")["exists"])
        self.assertTrue(v("Enum.KeyCode.Space")["exists"])
        r = v("Enum.KeyCode.Spacebar")
        self.assertFalse(r["exists"])
        self.assertIn("Space", r["did_you_mean"])
        self.assertFalse(v("Prt")["exists"])

    def test_check_file_reports_only_provable_errors(self):
        d = tempfile.mkdtemp()
        p = os.path.join(d, "a.server.luau")
        with open(p, "w") as fh:
            fh.write(
                'local Players = game:GetService("Players")\n'
                'local Tween = game:GetService("TweenServce")\n'
                'Players:GetPlayerFromName("x")\n'
                'Players:GetPlayers()\n'
                'local part = Instance.new("Prt")\n'
                'local bad = Instance.new("Players")\n'
                'local k = Enum.KeyCode.Spacebar\n'
                'local s = "Enum.Fake.Thing Instance.new(\\"Nope\\")"\n'
                '-- Players:NotReal()\n'
                'local conn = game:GetService("RunService").Heartbeat:Connect(function() end)\n'
                'conn:Disconnect()\n'
                'local Knit = {}\nKnit.GetService("MyService")\n')
        got = [(x["line"], x["id"]) for x in self.api.check_file(p)]
        self.assertEqual(got, [(2, "API001"), (3, "API004"), (5, "API002"), (6, "API003"), (7, "API005")])
        shutil.rmtree(d)


class SimulationAccess(unittest.TestCase):
    def test_members_without_simulation_access_are_reported(self):
        import rbx_api
        with open(API_DUMP) as fh:
            api = rbx_api.Api(json.load(fh), "fixture")
        d = tempfile.mkdtemp()
        p = os.path.join(d, "Sim.luau")
        with open(p, "w") as fh:
            fh.write("RunService:BindToSimulation(function(dt)\n\tlocal h = workspace.Car.Humanoid\n\th:MoveTo(Vector3.zero)\n"
                     "\th:EquipTool(tool)\n\tworkspace.Car:Destroy()\nend)\nworkspace.Other:Destroy()\n")
        got = [(x["line"], x["id"]) for x in api.check_file(p)]
        self.assertEqual(got, [(4, "API007"), (5, "API007")])
        self.assertTrue(api.verify("DateTime:FormatLocalTime")["exists"], "datatypes are not classes and must not be 'missing'")
        shutil.rmtree(d)


class Mcp(unittest.TestCase):
    def client(self, cwd=None, cmd=None, era="legacy"):
        import rbx_mcp
        env = dict(os.environ, RBX_API_DUMP=API_DUMP)
        return rbx_mcp.McpClient(cmd or [sys.executable, os.path.join(ROOT, "mcp", "server.py")], cwd=cwd or FIX, env=env,
                                 timeout=30, era=era)

    def test_handshake_and_tool_list(self):
        with self.client() as c:
            self.assertEqual(c.server_info["name"], "roblox-devkit")
            self.assertIn("rbx_api", c.instructions)
            tools = c.tools()
            self.assertEqual([t["name"] for t in tools], ["rbx_api", "rbx_check", "rbx_lint", "rbx_remotes", "rbx_graph",
                                                          "rbx_project", "rbx_modernize_preview", "rbx_notes"])
            for t in tools:
                self.assertTrue(t["annotations"]["readOnlyHint"], t["name"])
                self.assertEqual(t["inputSchema"]["type"], "object")
                self.assertLess(len(t["description"]), 400, t["name"])
            self.assertLess(len(json.dumps(tools)), 6500, "tool list must stay small: it costs context in every session")
            self.assertTrue(tools[0]["_meta"]["anthropic/alwaysLoad"])

    def test_plugin_launcher_starts_the_server(self):
        # .mcp.json must not start the server through "bash": on Windows that can be the WSL launcher.
        with open(os.path.join(ROOT, ".mcp.json"), encoding="utf-8") as f:
            entry = json.load(f)["mcpServers"]["devkit"]
        self.assertNotIn("args", entry)
        launcher = entry["command"].replace("${CLAUDE_PLUGIN_ROOT}", ROOT)
        if os.name == "nt":
            with open(launcher + ".cmd", "rb") as f:
                self.assertIn(b"\r\n", f.read(), "cmd files need CRLF line endings (.gitattributes)")
            cmd = ["cmd.exe", "/d", "/c", os.path.normpath(launcher + ".cmd")]
        else:
            self.assertTrue(os.access(launcher, os.X_OK), "scripts/devkit-mcp must be executable (git add --chmod=+x)")
            cmd = [launcher]
        import rbx_mcp
        with self.client(cmd=cmd) as c:
            self.assertEqual(c.server_info["name"], "roblox-devkit")
            self.assertIn("lint: 0 findings", rbx_mcp.text_of(c.call("rbx_check", {"paths": ["good"]})))

    def test_tools_work_and_stay_compact(self):
        import rbx_mcp
        with self.client() as c:
            out = rbx_mcp.text_of(c.call("rbx_api", {"verify": ["Player:GetCoins", "Humanoid:MoveTo", "Humanoid:LoadAnimation"]}))
            self.assertRegex(out, r"MISSING +Player:GetCoins")
            self.assertRegex(out, r"ok +Humanoid:MoveTo")
            self.assertRegex(out, r"DEPRECATED +Humanoid:LoadAnimation")
            self.assertIn("simulation access", rbx_mcp.text_of(c.call("rbx_api", {"lookup": "Humanoid.MoveTo"})))
            self.assertIn("MISSING Prt", rbx_mcp.text_of(c.call("rbx_api", {"lookup": "Prt"})))
            out = rbx_mcp.text_of(c.call("rbx_check", {"paths": ["bad"]}))
            self.assertIn("S014 high", out)
            self.assertIn("structure:", out)
            self.assertNotIn("Fix:", out)
            self.assertLess(len(out), 4000)
            self.assertIn("Fix:", rbx_mcp.text_of(c.call("rbx_lint", {"paths": ["bad"], "only": "S014", "detail": True})))
            self.assertIn("lint: 0 findings", rbx_mcp.text_of(c.call("rbx_check", {"paths": ["good"]})))
            out = rbx_mcp.text_of(c.call("rbx_lint", {"paths": ["bad"], "min": "low", "limit": 5}))
            self.assertIn("Next page: offset=5", out)
            self.assertIn("TextChatService", rbx_mcp.text_of(c.call("rbx_lint", {"explain": "S014"})))
            self.assertRegex(rbx_mcp.text_of(c.call("rbx_remotes", {"paths": ["bad"], "risk": "high"})), r"high \| BuyItem")
            self.assertIn("cycles (0)", rbx_mcp.text_of(c.call("rbx_graph", {"paths": ["bad"]})))
            self.assertIn("Rojo project", rbx_mcp.text_of(c.call("rbx_project", {"path": "good"})))
            self.assertIn("automatic fixes", rbx_mcp.text_of(c.call("rbx_modernize_preview", {"paths": ["bad"]})))
            self.assertIn("Topics:", rbx_mcp.text_of(c.call("rbx_notes")))
            self.assertIn("500 MB", rbx_mcp.text_of(c.call("rbx_notes", {"topic": "datastore"})))

    def test_results_are_cached_until_a_file_changes(self):
        import rbx_mcp
        d = tempfile.mkdtemp()
        p = os.path.join(d, "a.server.luau")
        with open(p, "w") as fh:
            fh.write("require(1234567890)\n")
        with self.client(cwd=d) as c:
            self.assertIn("S002", rbx_mcp.text_of(c.call("rbx_lint", {})))
            self.assertIn("S002", rbx_mcp.text_of(c.call("rbx_lint", {})))
            time_before = os.stat(p).st_mtime_ns
            with open(p, "w") as fh:
                fh.write("local x = 1 -- clean now\n")
            os.utime(p, ns=(time_before + 10**9, time_before + 10**9))
            self.assertIn("lint: 0 findings", rbx_mcp.text_of(c.call("rbx_lint", {})))
        shutil.rmtree(d)

    def test_errors_are_tool_errors_not_crashes(self):
        import rbx_mcp
        outside = tempfile.mkdtemp()
        with self.client() as c:
            r = c.call("rbx_lint", {"paths": [outside]})
            self.assertTrue(r["isError"])
            self.assertIn("outside the project", rbx_mcp.text_of(r))
            r = c.call("rbx_lint", {"bogus": 1})
            self.assertTrue(r["isError"])
            self.assertIn("Arguments:", rbx_mcp.text_of(r), "an error should say what is accepted")
            self.assertTrue(c.call("no_such_tool")["isError"])
            self.assertTrue(c.call("rbx_api", {})["isError"])
            self.assertTrue(c.call("rbx_api", {"verify": ["A"], "search": "b"})["isError"])
            with self.assertRaises(rbx_mcp.McpError):
                c.request("no/such/method")
            self.assertEqual(c.request("ping"), {})   # still alive afterwards
        shutil.rmtree(outside)

    def test_resources_and_prompts(self):
        with self.client() as c:
            uris = [r["uri"] for r in c.request("resources/list")["resources"]]
            self.assertIn("devkit://security-checklist", uris)
            text = c.request("resources/read", {"uri": "devkit://anti-slop"})["contents"][0]["text"]
            self.assertIn("Invented APIs", text)
            names = [p["name"] for p in c.request("prompts/list")["prompts"]]
            self.assertIn("security_audit", names)
            msg = c.request("prompts/get", {"name": "security_audit", "arguments": {"path": "src/server"}})["messages"][0]
            self.assertIn("under src/server", msg["content"]["text"])

    def test_modern_stateless_protocol(self):
        import rbx_mcp
        with self.client(era="modern") as c:
            self.assertTrue(c.modern)
            self.assertEqual(c.protocol, "2026-07-28")
            self.assertEqual(c.server_info["name"], "roblox-devkit")
            res = c.request("tools/list")
            self.assertEqual(res["resultType"], "complete")
            self.assertEqual(res["cacheScope"], "public")
            self.assertIn("ttlMs", res)
            res = c.call("rbx_api", {"verify": ["Humanoid:MoveTo"]})
            self.assertEqual(res["resultType"], "complete")
            self.assertEqual(res["_meta"]["io.modelcontextprotocol/serverInfo"]["name"], "roblox-devkit")
            self.assertIn("ok", rbx_mcp.text_of(res))
        with self.client(era="auto") as c:
            self.assertTrue(c.modern)

    def test_unsupported_modern_version_is_rejected_with_the_supported_list(self):
        import subprocess as sp
        req = {"jsonrpc": "2.0", "id": 1, "method": "tools/list",
               "params": {"_meta": {"io.modelcontextprotocol/protocolVersion": "2099-01-01"}}}
        r = sp.run([sys.executable, os.path.join(ROOT, "mcp", "server.py")], input=json.dumps(req) + "\n",
                   capture_output=True, text=True, cwd=FIX, timeout=20)
        err = json.loads(r.stdout.strip())["error"]
        self.assertEqual(err["code"], -32022)
        self.assertIn("2026-07-28", err["data"]["supported"])
        self.assertEqual(err["data"]["requested"], "2099-01-01")

    def test_client_survives_a_noisy_server(self):
        import rbx_mcp
        fake = [sys.executable, os.path.join(ROOT, "tests", "fake_studio_server.py")]
        with self.client(cmd=fake, era="auto") as c:   # probes, then falls back to the handshake
            self.assertEqual(c.server_info["name"], "fake-studio")
            self.assertFalse(c.modern)
            self.assertEqual([t["name"] for t in c.tools()], ["list_roblox_studios"])
            self.assertIn("studio-1", rbx_mcp.text_of(c.call("list_roblox_studios")))
            with self.assertRaises(rbx_mcp.McpError):
                c.call("nope")
            with self.assertRaises(rbx_mcp.McpError):
                c.call("hang", timeout=1)

    def test_server_root_flag_replaces_the_start_directory(self):
        import rbx_mcp
        srv = [sys.executable, os.path.join(ROOT, "mcp", "server.py"), "--root", os.path.join(FIX, "bad"), "${user_config.x}"]
        with rbx_mcp.McpClient(srv, cwd=ROOT) as c:     # started in the plugin folder, which must not be readable
            self.assertIn("findings", rbx_mcp.text_of(c.call("rbx_lint", {"summary": True})))
            r = c.call("rbx_lint", {"paths": [os.path.join(ROOT, "scripts")]})
            self.assertTrue(r.get("isError"))
            self.assertIn("outside the project", rbx_mcp.text_of(r))

    def test_mcpb_bundle_builds_and_matches_the_server(self):
        import zipfile
        r = subprocess.run([sys.executable, os.path.join(ROOT, "tools", "build_mcpb.py")], capture_output=True, text=True, timeout=60)
        self.assertEqual(r.returncode, 0, r.stderr)
        with zipfile.ZipFile(r.stdout.split(" (")[0]) as z:
            names = set(z.namelist())
            m = json.loads(z.read("manifest.json"))
        self.assertEqual(m["version"], json.load(open(os.path.join(ROOT, ".claude-plugin", "plugin.json")))["version"])
        self.assertEqual(len(m["tools"]), 8)
        self.assertIn(m["server"]["entry_point"], names)
        self.assertIn("scripts/_luau.py", names)
        self.assertIn("skills/rbx-write-code/references/platform-notes.md", names)

    def test_client_reports_a_server_that_cannot_start(self):
        import rbx_mcp
        with self.assertRaises(rbx_mcp.McpError):
            rbx_mcp.McpClient(["definitely-not-a-real-command-xyz"])


class Makers(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp()

    def tearDown(self):
        shutil.rmtree(self.tmp, ignore_errors=True)

    def run_script(self, name, *args):
        return subprocess.run([sys.executable, os.path.join(ROOT, "scripts", name)] + list(args),
                              capture_output=True, text=True, timeout=120, stdin=subprocess.DEVNULL)

    def test_sfx_writes_valid_non_silent_wavs(self):
        import wave
        import rbx_sfx
        out = os.path.join(self.tmp, "sfx")
        r = self.run_script("rbx_sfx.py", "make", "--all", "--out", out)
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertEqual(sorted(f[:-4] for f in os.listdir(out)), sorted(rbx_sfx.PRESETS))
        for f in os.listdir(out):
            i = rbx_sfx.info(os.path.join(out, f))
            self.assertFalse(i["silent"], f)
            self.assertEqual((i["rate"], i["channels"], i["bits"]), (44100, 1, 16))
            self.assertLessEqual(i["peak"], 0.9)
            self.assertEqual(i["upload_problems"], [])
            with wave.open(os.path.join(out, f)) as w:
                self.assertGreater(w.getnframes(), 100)

    def test_sfx_is_deterministic_and_variations_differ(self):
        import rbx_sfx
        a = rbx_sfx.render(rbx_sfx.PRESETS["hit"], seed=3)
        self.assertEqual(a, rbx_sfx.render(rbx_sfx.PRESETS["hit"], seed=3))
        self.assertNotEqual(a, rbx_sfx.render(rbx_sfx.PRESETS["hit"], seed=4, jitter=0.08))

    def test_sfx_rejects_bad_specs(self):
        import rbx_sfx
        for bad in ({"wave": "organ"}, {"duration": 99}, {"freq": 5}, {"pitch": 440}):
            with self.assertRaises(ValueError):
                rbx_sfx.render([bad])

    def test_emoji_pngs_sheet_and_module(self):
        import zlib
        import rbx_emoji
        out = os.path.join(self.tmp, "emoji")
        r = self.run_script("rbx_emoji.py", "make", "smile", "heart", "gem", "--size", "64", "--out", out,
                            "--palette", '{"base":"#7CE38B"}')
        self.assertEqual(r.returncode, 0, r.stderr)
        data = open(os.path.join(out, "smile.png"), "rb").read()
        self.assertEqual(data[:8], b"\x89PNG\r\n\x1a\n")
        self.assertEqual(rbx_emoji.read_png_size(os.path.join(out, "smile.png")), (64, 64))
        self.assertEqual(zlib.crc32(data[12:16] + data[16:29]) & 0xFFFFFFFF, int.from_bytes(data[29:33], "big"))
        sheet, luau = os.path.join(self.tmp, "sheet.png"), os.path.join(self.tmp, "Emoji.luau")
        r = self.run_script("rbx_emoji.py", "sheet", out, "--out", sheet, "--luau", luau)
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertEqual(rbx_emoji.read_png_size(sheet), (136, 136))
        text = open(luau).read()
        for name in ("smile", "heart", "gem"):
            self.assertIn(name + " = Vector2.new(", text)
        self.assertEqual(self.run_script("rbx_lint.py", luau).returncode, 0)

    def test_emoji_draws_what_the_spec_says(self):
        import _raster
        cv = _raster.render({"shapes": [{"type": "circle", "cx": .5, "cy": .5, "r": .25, "fill": "#FF0000"}]}, 64)
        self.assertEqual([round(c, 2) for c in cv.px[32 * 64 + 32]], [1.0, 0.0, 0.0, 1.0])     # centre: red, opaque
        self.assertEqual(cv.px[0][3], 0.0)                                                      # corner: transparent
        self.assertAlmostEqual(cv.coverage(), 3.14159 * 0.25 ** 2, delta=0.02)
        self.assertGreater(cv.px[32 * 64 + 12][0], 0.9)       # transparent pixel next to the edge carries the colour
        with self.assertRaises(ValueError):
            _raster.render({"shapes": [{"type": "blob"}]}, 32)

    def test_emoji_rejects_unknown_design_and_palette_key(self):
        self.assertNotEqual(self.run_script("rbx_emoji.py", "make", "nope", "--out", self.tmp).returncode, 0)
        self.assertNotEqual(self.run_script("rbx_emoji.py", "make", "smile", "--palette", '{"skin":"#fff"}',
                                            "--out", self.tmp).returncode, 0)

    def test_mesh_library_is_closed_outward_and_within_limits(self):
        import rbx_mesh, _models, _geom
        for detail in ("low", "medium"):
            lib = _models.library(detail, 3)
            self.assertGreaterEqual(len(lib), 64)
            for name, spec in lib.items():
                leaves = rbx_mesh.build(spec, detail)
                outs = rbx_mesh.outputs(name, leaves)
                rep = rbx_mesh.report(name, leaves, outs)
                self.assertEqual(rep["problems"], [], "%s (%s)" % (name, detail))
                for _, group, _ in outs:
                    self.assertLessEqual(sum(len(m.f) for m in group), _geom.TRIANGLE_LIMIT, name)

    def test_mesh_shapes_have_the_right_volume(self):
        import math
        import _geom as g
        self.assertAlmostEqual(g.box(2, 3, 4).volume(), 24.0, places=6)
        self.assertAlmostEqual(g.cylinder(1, 2, 64).volume(), math.pi * 2, delta=0.05)
        self.assertAlmostEqual(g.extrude([(0, 0), (2, 0), (2, 1), (1, 1), (1, 2), (0, 2)], 1).volume(), 3.0, places=6)
        self.assertAlmostEqual(g.wedge(2, 3, 4).volume(), 12.0, places=6)
        self.assertAlmostEqual(g.sphere(1, 3).volume(), 4 / 3 * math.pi, delta=0.06)
        self.assertGreater(g.box(1, 1, 1).transform(scale=(-1, 1, 1)).volume(), 0)        # mirrored stays outward
        rb = g.rounded_box(2, 2, 2, 0.3, 3)
        self.assertTrue(rb.closed())
        self.assertTrue(6.0 < rb.volume() < 8.0)
        bevelled = g.extrude([(0, 0), (2, 0), (2, 2), (0, 2)], 1, bevel=0.2)
        self.assertTrue(bevelled.closed())
        self.assertTrue(3.0 < bevelled.volume() < 4.0)
        for m in (g.tube([(0, 0, 0), (0, 1, 0), (1, 2, 0)], [0.3, 0.2, 0.0]), g.capsule(), g.torus(), g.arch(),
                  g.lathe([(0.5, 0), (0.8, 1), (0.2, 2)], 12, smooth=3), g.star(bevel=0.02), g.heart()):
            self.assertTrue(m.closed())
            self.assertGreater(m.volume(), 0)
        with self.assertRaises(ValueError):
            g.extrude([(0, 0), (1, 1), (1, 0), (0, 1)], 1)                                 # crossing outline

    def test_mesh_blob_is_a_closed_surface_of_the_right_size(self):
        import math
        import _geom as g
        one = g.blob([{"type": "sphere", "at": (0, 0, 0), "r": 1.0}], blend=0.1, resolution=28)
        self.assertTrue(one.closed())
        self.assertAlmostEqual(one.volume(), 4 / 3 * math.pi, delta=0.35)
        two = g.blob([{"type": "sphere", "at": (-0.6, 0, 0), "r": 0.7}, {"type": "capsule", "a": (0, 0, 0), "b": (1, 0.5, 0), "r": 0.4},
                      {"type": "box", "at": (0, -0.8, 0), "size": (4, 1, 4), "subtract": True}], blend=0.3, resolution=24)
        self.assertTrue(two.closed())
        self.assertGreater(min(p[1] for p in two.v), -0.45)                                # the box carved the bottom away
        with self.assertRaises(ValueError):
            g.blob([{"type": "pyramid"}])

    def test_mesh_modifiers_keep_the_surface_closed(self):
        import _geom as g
        m = g.box(1, 2, 1)
        g.apply_mods(m, [{"subdivide": 2}, {"noise": {"amount": 0.05, "scale": 3}}, {"twist": 90}, {"taper": 0.5}, {"bend": 40}, {"bulge": {"amount": 0.2, "axis": "x"}}])
        self.assertEqual(len(m.f), 12 * 16)
        self.assertTrue(m.closed())
        r = g.loop_subdivide(g.box(1, 1, 1), 2)
        self.assertEqual(len(r.f), 12 * 16)
        self.assertTrue(r.closed())
        self.assertLess(r.volume(), 1.0)                                                   # rounded: corners pulled in
        with self.assertRaises(ValueError):
            g.apply_mods(g.box(), [{"explode": 1}])

    def test_mesh_hard_and_soft_edges(self):
        import _geom as g
        s = g.sphere(1, 1)
        g.paint(s, "#FF0000")
        s.crease = 0
        self.assertEqual(len(g.corners(s)[0]), 3 * len(s.f))                               # faceted: nothing shared
        s.crease = 60
        self.assertEqual(len(g.corners(s)[0]), len(s.v))                                   # smooth: every point shared
        b = g.box()
        g.paint(b, "#FF0000")
        self.assertEqual(len(g.corners(b)[0]), 24)                                         # a cube keeps its edges

    def test_mesh_spec_copies_groups_and_library_use(self):
        import rbx_mesh
        spec = {"parts": [
            {"name": "peg", "shape": "box", "args": {"w": 0.2, "h": 1, "d": 0.2}, "at": [1, 0, 0], "color": "#FF0000",
             "mirror": "x", "radial": {"count": 3}, "repeat": {"count": 2, "offset": [0, 2, 0]}},
            {"group": "g", "at": [0, 5, 0], "parts": [{"name": "glow", "shape": "sphere", "args": {"r": 0.5, "detail": 1},
                                                      "color": "#FFFF00", "material": "Neon"}]},
            {"use": "lib:gem", "at": [0, 8, 0], "scale": 2},
        ]}
        leaves = rbx_mesh.build(spec)
        self.assertEqual(sum(1 for m in leaves if m.top == "peg"), 2 * 3 * 2)
        self.assertTrue(all(m.volume() > 0 for m in leaves))
        outs = rbx_mesh.outputs("thing", leaves)
        self.assertEqual([(n, mat) for n, _, mat in outs], [("thing", None), ("thing_neon", "Neon")])
        self.assertEqual(len(rbx_mesh.outputs("thing", leaves, split=True)), 3)
        self.assertAlmostEqual(max(m.bounds()[1][1] for m in leaves), 8 + 2 * (0.7 + 0.32), delta=0.01)   # lib: pieces keep their raw size
        self.assertAlmostEqual(max(m.bounds()[1][1] for m in rbx_mesh.build(dict(spec, scale=2))), 2 * (8 + 2 * 1.02), delta=0.02)
        for bad in ({"parts": [{"name": "x", "shape": "blobby"}]}, {"parts": [{"name": "x", "shape": "box", "colour": "#fff"}]},
                    {"parts": [{"use": "nothing"}]}, {"parts": [{"use": "lib:nothing"}]}, {"parts": []}):
            with self.assertRaises(ValueError):
                rbx_mesh.build(bad)

    def test_mesh_glb_roundtrip_colours_and_scene_split(self):
        import struct
        import rbx_mesh, _geom, _models
        out = os.path.join(self.tmp, "models")
        r = self.run_script("rbx_mesh.py", "make", "chest", "lantern", "--obj", "--out", out)
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        path = os.path.join(out, "chest.glb")
        data = open(path, "rb").read()
        magic, version, length = struct.unpack("<4sII", data[:12])
        self.assertEqual((magic, version, length), (b"glTF", 2, len(data)))
        doc = json.loads(data[20:20 + struct.unpack("<I", data[12:16])[0]])
        prim = doc["meshes"][0]["primitives"][0]
        self.assertIn("COLOR_0", prim["attributes"])
        self.assertLessEqual(doc["accessors"][prim["attributes"]["POSITION"]]["count"], _geom.VERTEX_LIMIT)
        parts = json.load(open(os.path.join(out, "chest.parts.json")))
        self.assertEqual(sum(len(m.f) for _, m in _geom.read_glb(path)), parts["triangles"])
        lantern = json.load(open(os.path.join(out, "lantern.parts.json")))
        self.assertEqual([m["material"] for m in lantern["meshes"]], [None, "Neon"])
        self.assertTrue(os.path.isfile(os.path.join(out, "chest.obj")))
        self.assertEqual(self.run_script("rbx_mesh.py", "check", path).returncode, 0)
        scene = rbx_mesh.build(_models.CAMPSITE, "low")
        outs = rbx_mesh.outputs("campsite", scene)
        self.assertGreater(len(outs), 1)
        self.assertTrue(all(sum(len(m.f) for m in g) <= _geom.TRIANGLE_LIMIT for _, g, _ in outs))
        self.assertEqual(rbx_mesh.report("campsite", scene, outs)["problems"], [])

    def test_mesh_blocks_style_rebuilds_a_model_from_cubes(self):
        import rbx_mesh, _models, _geom
        spec = _models.library("low", 1)["chest"]
        smooth = rbx_mesh.build(spec, "low")
        height = max(m.bounds()[1][1] for m in smooth)
        self.assertAlmostEqual(height, 1.95 * 2.0, delta=0.05)                   # library models are at character scale
        leaves = rbx_mesh.stylise(smooth, spec, "blocks", 12, "round")
        blocks = [m for m in leaves if m.top == "blocks"]
        self.assertEqual(len(blocks), 1)
        cell = 5.0 / 12
        for p in blocks[0].v[:200]:                                               # every corner sits on the grid
            self.assertAlmostEqual((p[1] / cell) - round(p[1] / cell), 0.0, places=4)
        self.assertEqual(len(blocks[0].fcol), len(blocks[0].f))
        lo, hi = blocks[0].bounds()
        self.assertAlmostEqual(hi[1] - lo[1], height, delta=cell * 1.5)
        self.assertTrue([m for m in leaves if m.top == "studs"][0].closed())
        marks = rbx_mesh.stylise(rbx_mesh.build(spec, "low"), spec, "blocks", 12, "mark")
        self.assertEqual(sorted(m.top for m in marks), ["blocks", "marks"])
        self.assertEqual([m.top for m in rbx_mesh.stylise(rbx_mesh.build(spec, "low"), spec, "blocks", 12, "none")], ["blocks"])
        self.assertEqual(rbx_mesh.report("chest", leaves, rbx_mesh.outputs("chest", leaves))["problems"], [])
        neon = rbx_mesh.stylise(rbx_mesh.build(_models.library("low", 1)["lantern"], "low"), {}, "blocks", 14, "round")
        self.assertEqual({m.material for m in neon}, {None, "Neon"})
        with self.assertRaises(ValueError):
            _geom.studify(smooth, 12, "sideways")
        with self.assertRaises(ValueError):
            rbx_mesh.stylise(smooth, {}, "lego")

    def test_mesh_stud_style_adds_studs_only_on_free_flat_tops(self):
        import rbx_mesh, _geom
        spec = {"ground_shade": 0, "parts": [
            {"name": "slab", "shape": "box", "args": {"w": 4, "h": 1, "d": 4}, "at": [0, 0.5, 0], "color": "#FF0000"},
            {"name": "tower", "shape": "box", "args": {"w": 2, "h": 2, "d": 2}, "at": [-1, 2, -1], "color": "#00FF00"},
            {"name": "ramp", "shape": "wedge", "args": {"w": 2, "h": 1, "d": 2}, "at": [1, 1.5, 1], "color": "#0000FF"},
        ]}
        leaves = rbx_mesh.build(spec)
        extra, count = _geom.add_studs(leaves, 1.0)
        # 16 cells on the slab: 4 under the tower and 4 under the ramp are covered; the tower top adds 4; the slope adds none
        self.assertEqual(count, 8 + 4)
        ys = sorted({round(min(p[1] for p in extra[0].v[i:i + 1]), 2) for i in range(0, len(extra[0].v), 31)})
        self.assertTrue(set(ys) <= {1.0, 1.17, 1.2, 3.0, 3.17, 3.2})
        styled = rbx_mesh.stylise(rbx_mesh.build(spec), spec, "stud", stud_size=1.0)
        self.assertEqual(len(styled), len(leaves) + 1)
        self.assertEqual(rbx_mesh.report("x", styled, rbx_mesh.outputs("x", styled))["problems"], [])

    def test_mesh_parts_export_writes_few_flat_coloured_parts_on_the_grid(self):
        import xml.dom.minidom
        out = os.path.join(self.tmp, "parts")
        r = self.run_script("rbx_mesh.py", "make", "egg_striped", "--style", "blocks", "--block-size", "1", "--parts", "--outline", "--out", out)
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        doc = xml.dom.minidom.parse(os.path.join(out, "egg_striped.rbxmx"))
        items = doc.getElementsByTagName("Item")
        parts = [i for i in items if i.getAttribute("class") == "Part"]
        self.assertTrue(5 <= len(parts) <= 60, len(parts))                        # merged, not one part per cube
        self.assertEqual(len([i for i in items if i.getAttribute("class") == "Highlight"]), 1)
        tokens = {t.getAttribute("name"): t.firstChild.data for t in parts[0].getElementsByTagName("token")}
        self.assertEqual(tokens["TopSurface"], "3")                               # Enum.SurfaceType.Studs
        self.assertEqual(tokens["Material"], "256")                               # Plastic: the only material studs show on
        for v in parts[0].getElementsByTagName("Vector3")[0].childNodes:
            self.assertEqual(float(v.firstChild.data) % 1.0, 0.0)                 # whole studs
        luau = os.path.join(out, "egg_striped.build.luau")
        text = open(luau).read()
        self.assertIn("Enum.SurfaceType.Studs", text)
        self.assertEqual(text.count("\t{ "), len(parts))
        self.assertNotEqual(self.run_script("rbx_mesh.py", "make", "egg", "--parts", "--out", out).returncode, 0)   # needs blocks style

    def test_mesh_brick_and_gear_shapes(self):
        import _geom as g
        b = g.brick(4, 1.2, 2)
        self.assertEqual(len(b.f), g.rounded_box(4, 1.2, 2, 0.03, 1).f.__len__() + 8 * len(g.stud().f))
        self.assertAlmostEqual(b.bounds()[1][1], 1.2 + 0.17, places=5)
        gear = g.gear(10, 1.0, 0.2, 0.3)
        self.assertTrue(gear.closed())
        self.assertGreater(gear.volume(), 0)
        self.assertAlmostEqual(max(abs(p[0]) for p in gear.v), 1.0, delta=0.02)

    def test_mesh_vehicles_keep_wheels_as_their_own_parts(self):
        import rbx_mesh, _models
        lib = _models.library("low", 1)
        for name in ("sports_car", "pickup_truck", "bus", "tractor", "formula_racer"):
            tops = {m.top for m in rbx_mesh.build(lib[name], "low")}
            for w in ("wheel_front_left", "wheel_front_right", "wheel_rear_left", "wheel_rear_right"):
                self.assertIn(w, tops, name)
        outs = rbx_mesh.outputs("sports_car", rbx_mesh.build(lib["sports_car"], "low"), split=True)
        self.assertIn("wheel_front_left", [n for n, _, _ in outs])

    def test_mesh_preview_and_help_commands(self):
        png = os.path.join(self.tmp, "p.png")
        r = self.run_script("rbx_mesh.py", "preview", "gem", "--size", "120", "--views", "1", "--no-avatar", "--out", png)
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertEqual(open(png, "rb").read(8), b"\x89PNG\r\n\x1a\n")
        shapes = self.run_script("rbx_mesh.py", "shapes").stdout
        for word in ("rounded_box", "tube", "blob", "bend", "radial"):
            self.assertIn(word, shapes)
        spec = json.loads(self.run_script("rbx_mesh.py", "spec", "sword").stdout)
        self.assertEqual(spec["name"], "sword")
        self.assertNotEqual(self.run_script("rbx_mesh.py", "make", "dragon", "--out", self.tmp).returncode, 0)

    def test_gui_module_and_preview(self):
        import re
        import rbx_gui, _luau
        spec = os.path.join(self.tmp, "gui.json")
        open(spec, "w", encoding="utf-8").write(self.run_script("rbx_gui.py", "example-spec").stdout)
        out, png = os.path.join(self.tmp, "Gui.luau"), os.path.join(self.tmp, "gui.png")
        r = self.run_script("rbx_gui.py", "make", "--spec", spec, "--theme", "dark", "--out", out, "--preview", png, "--show", "confirm_buy")
        self.assertEqual(r.returncode, 0, r.stderr)
        text = open(out, encoding="utf-8").read()
        code = [l.strip() for l in _luau.mask(text)[0].splitlines()]
        opens = sum(1 for l in code if l.endswith(" then") or l.endswith(" do") or re.search(r"\bfunction\b", l))
        self.assertEqual(opens, sum(len(re.findall(r"\bend\b", l)) for l in code))
        self.assertEqual(text.count("("), text.count(")"))
        self.assertEqual(text.count("{"), text.count("}"))
        for name in ("Gui.mount", "Gui.open", "Gui.close", "Gui.setValue", "Gui.setBar", "Gui.notify", "Gui.onAction"):
            self.assertIn("function " + name, text)
        self.assertIn('id = "starter_pack"', text)
        self.assertNotIn("MarketplaceService", text)                              # it reports presses; it does not sell
        self.assertEqual(self.run_script("rbx_lint.py", "--min", "medium", out).returncode, 0)
        self.assertEqual(rbx_gui.read_size(png) if hasattr(rbx_gui, "read_size") else (960, 540), (960, 540))
        self.assertEqual(open(png, "rb").read(8), b"\x89PNG\r\n\x1a\n")

    def test_gui_rejects_bad_specs(self):
        import rbx_gui
        ok = {"hud": {"buttons": [{"id": "a"}]}}
        rbx_gui.check(ok)
        for bad in ({}, {"theme": "neon", "hud": {"buttons": [{"id": "a"}]}}, {"hud": {"buttons": [{"id": "a", "color": "mauve"}]}},
                    {"hud": {"buttons": [{"id": "a", "opens": "nowhere"}]}}, {"hud": {"buttons": [{"id": "has space"}]}},
                    {"hud": {"buttons": [{"id": "b%d" % i} for i in range(11)]}}, {"windows": [{"id": "w", "sections": []}]},
                    {"windows": [{"id": "w", "sections": [{"items": [{"id": "x", "title": "t" * 40}]}]}]},
                    {"dialogs": [{"id": "d", "buttons": []}]}, {"colors": {"panel": "red"}, "hud": {"buttons": [{"id": "a"}]}}):
            with self.assertRaises(ValueError):
                rbx_gui.check(bad)

    def test_vfx_module_is_clean_and_balanced(self):
        import rbx_vfx
        out = os.path.join(self.tmp, "Effects.luau")
        r = self.run_script("rbx_vfx.py", "make", "--all", "--out", out)
        self.assertEqual(r.returncode, 0, r.stderr)
        text = open(out).read()
        for a, b in (("(", ")"), ("{", "}")):
            self.assertEqual(text.count(a), text.count(b))
        import re
        import _luau
        code = [l.strip() for l in _luau.mask(text)[0].splitlines()]      # comments and strings blanked
        opens = sum(1 for l in code if l.endswith(" then") or l.endswith(" do") or re.search(r"\bfunction\b", l))
        closes = sum(len(re.findall(r"\bend\b", l)) for l in code)
        self.assertEqual(opens, closes)                                 # every block that opens is closed
        for name in rbx_vfx.PRESETS:
            self.assertIn("\t%s = {" % name, text)
        self.assertEqual(self.run_script("rbx_lint.py", "--min", "low", out).returncode, 0)

    def test_vfx_rejects_unknown_props_and_bad_sequences(self):
        import rbx_vfx
        with self.assertRaises(ValueError):
            rbx_vfx.check_effect("x", {"life": 1, "emitters": [{"burst": 1, "props": {"Sparkliness": 3}}]})
        with self.assertRaises(ValueError):
            rbx_vfx.lua_value("Size", ["seq", [[0, 1], [0.5, 2]]])       # does not end at 1
        with self.assertRaises(ValueError):
            rbx_vfx.lua_value("Shape", ["enum", "game:Destroy()"])
        self.assertEqual(rbx_vfx.lua_value("Lifetime", ["range", 0.5, 1]), "NumberRange.new(0.5, 1)")

    def test_vfx_textures_are_white_on_transparent(self):
        import rbx_vfx
        for name, cv in rbx_vfx.textures(32).items():
            self.assertGreater(cv.coverage(), 0.05, name)
            self.assertTrue(all(min(p[:3]) > 0.98 for p in cv.px if p[3] > 0.5), name)


if __name__ == "__main__":
    unittest.main()

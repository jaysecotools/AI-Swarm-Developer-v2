from tools import Toolbox

def test(toolbox: Toolbox, expected_routes: list[str] | None = None) -> dict:
    expected_routes = expected_routes or ["/"]
    report = {"checks": [], "passed": True}

    build = toolbox.run_command("npm run build")
    report["checks"].append({"name": "build", "ok": build.ok,
                             "detail": (build.output or build.error)[-2000:]})
    if not build.ok:
        report["passed"] = False

    dist_check = toolbox.run_command("ls dist")
    report["checks"].append({"name": "dist_exists", "ok": dist_check.ok,
                             "detail": dist_check.output[:500]})
    if not dist_check.ok:
        report["passed"] = False

    index = toolbox.read_file("dist/index.html")
    has_script = index.ok and ".js" in index.output
    report["checks"].append({"name": "index_has_bundle", "ok": has_script,
                             "detail": "" if has_script else "no .js reference in dist/index.html"})
    if not has_script:
        report["passed"] = False

    app = toolbox.read_file("src/App.tsx")
    missing = [r for r in expected_routes
               if r != "/" and app.ok
               and f'"{r}"' not in app.output
               and f"'{r}'" not in app.output]
    report["checks"].append({"name": "routes_present", "ok": not missing,
                             "detail": f"missing: {missing}" if missing else "ok"})
    if missing:
        report["passed"] = False

    return report
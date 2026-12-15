#!/usr/bin/env python3
from __future__ import annotations

import json
import hashlib
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PLUGIN_NAME = "flipbelt-product-intelligence-personal"
PLUGIN = ROOT / "plugins" / PLUGIN_NAME
MARKETPLACE = ROOT / ".agents" / "plugins" / "marketplace.json"
MANIFEST = PLUGIN / ".codex-plugin" / "plugin.json"
GROK_MARKETPLACE = ROOT / ".grok-plugin" / "marketplace.json"
GROK_MANIFEST = PLUGIN / "plugin.json"
PROVENANCE = ROOT / "SOURCE-PROVENANCE.json"
EXPECTED_SKILLS = {
    "flipbelt-brand-advisor",
    "flipbelt-chief-advisor",
    "flipbelt-knowledge-foundation",
    "flipbelt-material-expert",
    "flipbelt-product-expert",
    "flipbelt-review-specialist",
    "flipbelt-running-expert",
    "flipbelt-sizing-expert",
}
SEMVER = re.compile(r"^\d+\.\d+\.\d+(?:-[0-9A-Za-z.-]+)?(?:\+[0-9A-Za-z.-]+)?$")
SECRET = re.compile(
    r"(?i)(access[_-]?key|client[_-]?secret|private[_-]?key|password)\s*[:=]\s*[\"']?[a-z0-9+/_.-]{12,}"
    r"|bearer\s+[a-z0-9._-]{20,}"
)
ABSOLUTE_PATH = re.compile(r"(?i)(?:[a-z]:\\users\\|/users/|/home/)")


def load_json(path: Path, errors: list[str]) -> dict:
    try:
        value = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        errors.append(f"{path.relative_to(ROOT)}: invalid JSON: {exc}")
        return {}
    if not isinstance(value, dict):
        errors.append(f"{path.relative_to(ROOT)}: root must be an object")
        return {}
    return value


def synced_tree_sha256(plugin: Path) -> tuple[int, str]:
    files = sorted(
        (path for area in ("shared", "skills") for path in (plugin / area).rglob("*") if path.is_file()),
        key=lambda path: path.relative_to(plugin).as_posix(),
    )
    digest = hashlib.sha256()
    for path in files:
        relative = path.relative_to(plugin).as_posix()
        file_hash = hashlib.sha256(path.read_bytes()).hexdigest()
        digest.update(f"{relative}\0{file_hash}\n".encode())
    return len(files), digest.hexdigest()


AI_ASSET_NAME = "flipbelt-ai-asset-center-personal"
AI_ASSET_TARGET = "personal"
AI_ASSET_REMOTE_URL = "https://jtzhzt.flipbeltchina.com/mcp"
AI_ASSET_KNOWLEDGE_APP_ID = "asdk_app_6a96a5e762008191a4ec2f8b129cc671"


def tree_sha256(files: dict[str, str]) -> str:
    digest = hashlib.sha256()
    for relative, file_hash in sorted(files.items()):
        digest.update(f"{relative}\0{file_hash}\n".encode())
    return digest.hexdigest()


AI_ASSET_SKILLS = {
    "flipbelt-ai-asset-registrar",
    "flipbelt-ai-workflow-incubator",
}


def validate_ai_asset(errors: list[str]) -> None:
    plugin = ROOT / "plugins" / AI_ASSET_NAME
    manifest = load_json(plugin / ".codex-plugin/plugin.json", errors)
    provenance = load_json(plugin / "SOURCE-PROVENANCE.json", errors)
    version = manifest.get("version")
    remote = version == "0.2.0"
    if (manifest.get("name") != AI_ASSET_NAME or not isinstance(version, str)
            or version not in {"0.1.0", "0.2.0"}):
        errors.append("ai-asset: plugin name or version mismatch")
    for key in ("description", "author", "interface"):
        if not manifest.get(key):
            errors.append(f"ai-asset: missing manifest field {key}")
    if manifest.get("skills") != "./skills/":
        errors.append("ai-asset: skills path must be ./skills/")

    app_id = None
    if not remote:
        if any(key in manifest for key in ("apps", "mcpServers")):
            errors.append("ai-asset: legacy connection dependencies must not be bundled")
    elif AI_ASSET_TARGET == "team":
        if manifest.get("apps") != "./.app.json" or "mcpServers" in manifest:
            errors.append("ai-asset: remote team distribution requires only the Workspace App reference")
        app_manifest = load_json(plugin / ".app.json", errors)
        apps = app_manifest.get("apps")
        entry = apps.get("flipbelt-ai-assets") if isinstance(apps, dict) else None
        app_id = entry.get("id") if isinstance(entry, dict) else None
        if (not isinstance(app_id, str) or len(app_id) > 200
                or not re.fullmatch(r"asdk_app_[A-Za-z0-9][A-Za-z0-9_-]*", app_id)):
            errors.append("ai-asset: a normalized asset Workspace App ID is required")
        elif app_id == AI_ASSET_KNOWLEDGE_APP_ID:
            errors.append("ai-asset: the read-only Knowledge App cannot bind the asset service")
        if (app_manifest != {"apps": {"flipbelt-ai-assets": {"id": app_id, "required": True}}}
                or not isinstance(entry, dict) or entry.get("required") is not True):
            errors.append("ai-asset: the asset Workspace App must be the sole required App")
    else:
        if manifest.get("mcpServers") != "./.mcp.json" or "apps" in manifest:
            errors.append("ai-asset: remote personal distribution requires only the MCP reference")
        mcp = load_json(plugin / ".mcp.json", errors)
        if mcp != {"mcpServers": {"flipbelt-ai-assets": {"type": "http", "url": AI_ASSET_REMOTE_URL}}}:
            errors.append("ai-asset: only the exact public asset HTTP MCP without credentials is allowed")

    if AI_ASSET_TARGET == "personal":
        root_manifest = load_json(plugin / "plugin.json", errors)
        if any(root_manifest.get(key) != manifest.get(key) for key in ("name", "version", "description")):
            errors.append("ai-asset: standard discovery manifest identity mismatch")
        if any(key in root_manifest for key in ("skills", "mcpServers", "apps", "interface", "policy")):
            errors.append("ai-asset: standard discovery manifest contains host-specific fields")

    skill_files = {f"skills/{name}/{relative}"
                   for name in AI_ASSET_SKILLS
                   for relative in ("SKILL.md", "references/CONNECTOR.md", "references/PILOT.md")}
    allowed_files = skill_files | {
        ".codex-plugin/plugin.json", "README.md", "CONNECTORS.md", "SOURCE-PROVENANCE.json",
    }
    if AI_ASSET_TARGET == "personal":
        allowed_files.add("plugin.json")
    if remote:
        allowed_files.add(".app.json" if AI_ASSET_TARGET == "team" else ".mcp.json")
    actual = {}
    for path in sorted(plugin.rglob("*")):
        relative = path.relative_to(plugin).as_posix()
        if path.is_symlink() or getattr(path.lstat(), "st_file_attributes", 0) & 0x400:
            errors.append(f"ai-asset: symlink or reparse point is forbidden: {relative}")
            continue
        if not path.is_file():
            continue
        actual[relative] = hashlib.sha256(path.read_bytes()).hexdigest()
        if relative not in allowed_files:
            errors.append(f"ai-asset: unexpected distribution file: {relative}")
        try:
            text = path.read_text(encoding="utf-8")
        except UnicodeDecodeError:
            errors.append(f"ai-asset: binary file is forbidden: {relative}")
            continue
        if SECRET.search(text):
            errors.append(f"ai-asset: possible secret pattern: {relative}")
        if re.search(r"(?i)(?:\b[a-z]:[\\/]|/users/|/home/)", text):
            errors.append(f"ai-asset: local absolute path is forbidden: {relative}")
        if not remote and "asdk_app_" in text:
            errors.append(f"ai-asset: Workspace App ID is forbidden: {relative}")
        elif remote:
            # Prefix examples with an ellipsis are documentation, not App references.
            ids = re.findall(r"\b(?:plugin_)?asdk_app_[A-Za-z0-9][A-Za-z0-9_-]*\b", text)
            allowed_ids = {app_id} if AI_ASSET_TARGET == "team" and isinstance(app_id, str) and relative in {
                ".app.json", "SOURCE-PROVENANCE.json",
            } else set()
            if any(value not in allowed_ids for value in ids):
                errors.append(f"ai-asset: unexpected Workspace App ID: {relative}")
    if set(actual) != allowed_files:
        errors.append("ai-asset: exact two-Skill distribution file set mismatch")
    for name in AI_ASSET_SKILLS:
        entry = plugin / "skills" / name / "SKILL.md"
        if entry.is_file() and not re.search(
                rf"(?m)^name:\s*{re.escape(name)}\s*$", entry.read_text(encoding="utf-8")):
            errors.append(f"ai-asset: Skill frontmatter name mismatch: {name}")
    connection = plugin / "CONNECTORS.md"
    if connection.is_file():
        text = connection.read_text(encoding="utf-8").lower()
        markers = ("oauth", "13", AI_ASSET_REMOTE_URL) if remote else ("windows", "stdio", "16")
        if any(marker not in text for marker in markers):
            errors.append("ai-asset: missing remote OAuth connection description" if remote
                          else "ai-asset: missing local connector dependency description")

    if provenance.get("schema_version") != "1.0" or provenance.get("role") != "downstream-distribution":
        errors.append("ai-asset: provenance schema or role mismatch")
    expected_repository = ("https://github.com/FlipBelt/Digital-Asset-Management-Space" if remote
                           else "flipbelt-ai-asset-center")
    if (provenance.get("canonical_repository") != expected_repository
            or remote and provenance.get("canonical_project") != "flipbelt-ai-asset-center"):
        errors.append("ai-asset: canonical repository mismatch")
    if not re.fullmatch(r"[0-9a-f]{40}", str(provenance.get("canonical_commit", ""))):
        errors.append("ai-asset: canonical commit must be a full Git SHA")
    if provenance.get("canonical_version") != version or provenance.get("target_plugin") != AI_ASSET_NAME:
        errors.append("ai-asset: provenance version or target mismatch")
    if provenance.get("synced_paths") != ["skills"]:
        errors.append("ai-asset: synced paths mismatch")
    if not isinstance(provenance.get("canonical_worktree_dirty"), bool):
        errors.append("ai-asset: canonical worktree state is required")
    if not re.fullmatch(r"[0-9a-f]{64}", str(provenance.get("source_tree_sha256", ""))):
        errors.append("ai-asset: source tree SHA-256 is required")
    copied = {relative: digest for relative, digest in actual.items() if relative in skill_files}
    if provenance.get("copied_files") != copied:
        errors.append("ai-asset: copied Skill hashes mismatch")
    if remote:
        expected_profile = "workspace-app-candidate" if AI_ASSET_TARGET == "team" else "remote-oauth-candidate"
        if (provenance.get("target_host") != AI_ASSET_TARGET
                or provenance.get("connection_profile") != expected_profile
                or provenance.get("remote_mcp_url") != AI_ASSET_REMOTE_URL):
            errors.append("ai-asset: remote profile or service provenance mismatch")
        if "workspace_app_id" not in provenance or provenance.get("workspace_app_id") != app_id:
            errors.append("ai-asset: Workspace App provenance mismatch")
        for field in ("workspace_app_binding_verified", "remote_deployment_verified", "host_runtime_verified"):
            if not isinstance(provenance.get(field), bool):
                errors.append(f"ai-asset: explicit verification state is required: {field}")
        source_files = provenance.get("source_files")
        expected_sources = {".agents/" + relative for relative in skill_files} | {
            "plugin/metadata.json", "plugin/README.md", "plugin/CONNECTORS.md",
        }
        if (not isinstance(source_files, dict) or set(source_files) != expected_sources
                or any(not isinstance(value, str) or not re.fullmatch(r"[0-9a-f]{64}", value)
                       for value in source_files.values())):
            errors.append("ai-asset: exact canonical source file hashes are required")
        else:
            if provenance.get("source_tree_sha256") != tree_sha256(source_files):
                errors.append("ai-asset: canonical source tree digest mismatch")
            if any(source_files.get(".agents/" + relative) != digest for relative, digest in copied.items()):
                errors.append("ai-asset: copied Skills differ from canonical source hashes")
    distribution = {relative: digest for relative, digest in actual.items()
                    if relative != "SOURCE-PROVENANCE.json"}
    if (provenance.get("distribution_files") != distribution
            or provenance.get("distribution_tree_sha256") != tree_sha256(distribution)):
        errors.append("ai-asset: distribution file or tree hashes mismatch")


def main() -> int:
    errors: list[str] = []
    marketplace = load_json(MARKETPLACE, errors)
    grok_marketplace = load_json(GROK_MARKETPLACE, errors)
    provenance = load_json(PROVENANCE, errors)
    if marketplace.get("name") != "flipbelt-personal":
        errors.append("marketplace name must be flipbelt-personal")
    entries = marketplace.get("plugins")
    if not isinstance(entries, list) or len(entries) != 2:
        errors.append("Codex marketplace must contain exactly two plugins")
        entries = []
    if [entry.get("name") for entry in entries if isinstance(entry, dict)] != [PLUGIN_NAME, AI_ASSET_NAME]:
        errors.append("Codex marketplace plugin order mismatch")
    for entry in entries:
        if not isinstance(entry, dict):
            errors.append("marketplace entry must be an object")
            continue
        name = entry.get("name")
        if entry.get("source") != {"source": "local", "path": f"./plugins/{name}"}:
            errors.append("marketplace source must point to the personal plugin")
        if entry.get("policy") != {"installation": "AVAILABLE", "authentication": "ON_USE"}:
            errors.append("marketplace policy mismatch")
        if entry.get("category") != "Productivity":
            errors.append("marketplace category mismatch")
        if name == AI_ASSET_NAME:
            asset_manifest = load_json(ROOT / "plugins" / name / ".codex-plugin/plugin.json", errors)
            if asset_manifest.get("version") == "0.2.0" and entry.get("version") != "0.2.0":
                errors.append("ai-asset: marketplace version must match the remote plugin")

    manifest = load_json(MANIFEST, errors)
    grok_manifest = load_json(GROK_MANIFEST, errors)
    source_commit = provenance.get("canonical_commit")
    if provenance.get("role") != "downstream-public-distribution":
        errors.append("SOURCE-PROVENANCE.json: invalid distribution role")
    if provenance.get("canonical_repository") != "flipbelt-product-intelligence (local-only)":
        errors.append("SOURCE-PROVENANCE.json: invalid canonical repository")
    if not isinstance(source_commit, str) or not re.fullmatch(r"[0-9a-f]{40}", source_commit):
        errors.append("SOURCE-PROVENANCE.json: canonical_commit must be a full Git SHA")
    if provenance.get("canonical_version") != "0.3.0":
        errors.append("SOURCE-PROVENANCE.json: unexpected canonical version")
    if provenance.get("target_plugin") != PLUGIN_NAME:
        errors.append("SOURCE-PROVENANCE.json: target plugin mismatch")
    if provenance.get("synced_paths") != ["shared", "skills"]:
        errors.append("SOURCE-PROVENANCE.json: synced paths mismatch")
    file_count, tree_hash = synced_tree_sha256(PLUGIN)
    if provenance.get("synced_file_count") != file_count:
        errors.append("SOURCE-PROVENANCE.json: synced file count mismatch")
    if provenance.get("synced_tree_sha256") != tree_hash:
        errors.append("SOURCE-PROVENANCE.json: synced tree SHA-256 mismatch")
    if manifest.get("name") != PLUGIN_NAME:
        errors.append("plugin manifest name mismatch")
    version = manifest.get("version")
    if not isinstance(version, str) or not SEMVER.fullmatch(version):
        errors.append("plugin version must be strict semver")
    if manifest.get("skills") != "./skills/":
        errors.append("plugin skills path must be ./skills/")
    if "mcpServers" in manifest or (PLUGIN / ".mcp.json").exists():
        errors.append("personal plugin must be Skills-only without bundled MCP configuration")
    if "apps" in manifest or (PLUGIN / ".app.json").exists():
        errors.append("personal plugin must not contain a Workspace App reference")

    if grok_marketplace.get("name") != "flipbelt-personal":
        errors.append("Grok marketplace name must be flipbelt-personal")
    if grok_marketplace.get("owner") != {"name": "FlipBelt"}:
        errors.append("Grok marketplace owner mismatch")
    grok_entries = grok_marketplace.get("plugins")
    if not isinstance(grok_entries, list) or len(grok_entries) != 1:
        errors.append("Grok marketplace must contain exactly one plugin")
        grok_entries = []
    if grok_entries:
        grok_entry = grok_entries[0]
        if grok_entry.get("name") != PLUGIN_NAME:
            errors.append("Grok marketplace plugin name mismatch")
        if grok_entry.get("source") != {
            "type": "local",
            "path": f"./plugins/{PLUGIN_NAME}",
        }:
            errors.append("Grok marketplace source must point to the personal plugin")
        if grok_entry.get("category") != "productivity":
            errors.append("Grok marketplace category mismatch")
        if grok_entry.get("version") != version:
            errors.append("Grok marketplace version must match the Codex manifest")
        if grok_entry.get("homepage") != "https://wiki.flipbeltchina.com/mcp-guide":
            errors.append("Grok marketplace homepage mismatch")
        if grok_entry.get("domains") != ["wiki.flipbeltchina.com"]:
            errors.append("Grok marketplace domains mismatch")

    if grok_manifest.get("name") != PLUGIN_NAME:
        errors.append("Grok plugin manifest name mismatch")
    if grok_manifest.get("version") != version:
        errors.append("Grok plugin manifest version must match the Codex manifest")
    if grok_manifest.get("homepage") != "https://wiki.flipbeltchina.com/mcp-guide":
        errors.append("Grok plugin manifest homepage mismatch")
    if any(key in grok_manifest for key in ("skills", "mcpServers", "apps", "interface", "policy")):
        errors.append("Grok plugin manifest must rely on standard discovery without Codex-only fields")

    skill_root = PLUGIN / "skills"
    skills = {path.name for path in skill_root.iterdir() if path.is_dir()} if skill_root.is_dir() else set()
    if skills != EXPECTED_SKILLS:
        errors.append(f"expert Skill set mismatch: {sorted(skills)}")
    for skill_name in sorted(EXPECTED_SKILLS):
        skill_md = skill_root / skill_name / "SKILL.md"
        if not skill_md.is_file():
            errors.append(f"{skill_name}: missing SKILL.md")
            continue
        text = skill_md.read_text(encoding="utf-8")
        if not re.search(rf"(?m)^name:\s*{re.escape(skill_name)}\s*$", text):
            errors.append(f"{skill_name}: frontmatter name mismatch")

    review = PLUGIN / "skills" / "flipbelt-review-specialist"
    for relative in [
        "references/document-review-contract.md",
        "scripts/compare_size_chart.ps1",
        "evals/cases.json",
    ]:
        if not (review / relative).is_file():
            errors.append(f"{PLUGIN_NAME}: missing review parity asset {relative}")
    review_text = (review / "SKILL.md").read_text(encoding="utf-8") if (review / "SKILL.md").is_file() else ""
    for marker in ["PASS", "FAIL", "MISSING", "NO-SOURCE", "search_flipbelt_kb", "get_flipbelt_page", "get_flipbelt_asset"]:
        if marker not in review_text:
            errors.append(f"{PLUGIN_NAME}: Review Specialist missing contract marker {marker}")

    plugin_dirs = {path.name for path in (ROOT / "plugins").iterdir() if path.is_dir()}
    if plugin_dirs != {PLUGIN_NAME, AI_ASSET_NAME}:
        errors.append(f"unexpected plugin directories: {sorted(plugin_dirs)}")

    validate_ai_asset(errors)

    for path in ROOT.rglob("*"):
        if not path.is_file() or any(part in {".git", ".tmp", "__pycache__"} for part in path.parts) or path.suffix.lower() == ".png":
            continue
        try:
            text = path.read_text(encoding="utf-8")
        except UnicodeDecodeError:
            errors.append(f"{path.relative_to(ROOT)}: unexpected binary file")
            continue
        is_validator = path.resolve() == Path(__file__).resolve()
        if not is_validator:
            if SECRET.search(text):
                errors.append(f"{path.relative_to(ROOT)}: possible secret pattern")
            if ABSOLUTE_PATH.search(text):
                errors.append(f"{path.relative_to(ROOT)}: user-specific absolute path")
            if "asdk_app_" in text and not path.is_relative_to(ROOT / "plugins" / AI_ASSET_NAME):
                errors.append(f"{path.relative_to(ROOT)}: Workspace App ID is forbidden")
        if any(line.endswith((" ", "\t")) for line in text.splitlines()):
            errors.append(f"{path.relative_to(ROOT)}: trailing whitespace")
        if re.search(r"(?m)^(<<<<<<< .+|=======|>>>>>>> .+)$", text):
            errors.append(f"{path.relative_to(ROOT)}: merge marker")

    if errors:
        print("PERSONAL MARKETPLACE VALIDATION FAILED")
        for error in errors:
            print(f"- {error}")
        return 1

    asset_mcp = int((ROOT / "plugins" / AI_ASSET_NAME / ".mcp.json").is_file())
    print(f"PERSONAL MARKETPLACE VALIDATION PASSED: plugins=2 skills=10 mcp={asset_mcp} workspace_apps=0 grok_plugins=1")
    return 0


if __name__ == "__main__":
    sys.exit(main())

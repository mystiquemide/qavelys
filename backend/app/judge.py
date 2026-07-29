from __future__ import annotations

from html import escape
from urllib.parse import quote


def render_judge_page(
    receipt: dict[str, object],
    verification: dict[str, object],
    *,
    public_base_url: str,
    bucket: str,
) -> str:
    run_id = _text(receipt.get("run_id"))
    asset_key = _text(receipt.get("asset_key"))
    rule = _mapping(receipt.get("rule"))
    genblaze = _mapping(receipt.get("genblaze"))
    b2 = _mapping(receipt.get("b2"))
    hashes = _mapping(receipt.get("hashes"))
    quality = _mapping(receipt.get("quality_gate"))
    winner = _mapping(quality.get("winner"))
    rejects = b2.get("rejects", [])
    checks = _mapping(verification.get("checks"))
    verified = verification.get("verified") is True

    asset_path = f"/assets/{quote(asset_key, safe='/')}"
    curl_command = f"curl -i {public_base_url.rstrip('/')}{asset_path}"
    reject_rows = _reject_rows(rejects)
    check_rows = "".join(
        f'<li><span>{escape(name.replace("_", " ").title())}</span>'
        f'<strong class="{"pass" if passed else "fail"}">'
        f'{"PASS" if passed else "FAIL"}</strong></li>'
        for name, passed in checks.items()
    )

    return f"""<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>Run {escape(run_id)} | Generative S3 Origin</title>
  <style>
    :root {{
      color-scheme: light;
      --ink: #1c2329;
      --muted: #66717a;
      --line: #d8dde1;
      --surface: #ffffff;
      --subtle: #f4f6f7;
      --orange: #e85524;
      --green: #18794e;
      --red: #b42318;
      --teal: #176b70;
    }}
    * {{ box-sizing: border-box; }}
    body {{
      margin: 0;
      background: var(--subtle);
      color: var(--ink);
      font: 14px/1.5 Inter, ui-sans-serif, system-ui, -apple-system, BlinkMacSystemFont, "Segoe UI", sans-serif;
      letter-spacing: 0;
    }}
    header {{
      border-bottom: 1px solid var(--line);
      background: var(--surface);
    }}
    .bar, main {{
      width: min(1180px, calc(100% - 32px));
      margin: 0 auto;
    }}
    .bar {{
      min-height: 64px;
      display: flex;
      align-items: center;
      justify-content: space-between;
      gap: 20px;
    }}
    .brand {{ display: flex; align-items: center; gap: 12px; font-weight: 750; }}
    .brand-mark {{ width: 8px; height: 30px; background: var(--orange); }}
    .run-state {{ color: {"var(--green)" if verified else "var(--red)"}; font-weight: 750; }}
    main {{ padding: 28px 0 48px; }}
    .title-row {{
      display: flex;
      justify-content: space-between;
      align-items: end;
      gap: 24px;
      margin-bottom: 20px;
    }}
    h1 {{ margin: 0; font-size: 28px; line-height: 1.15; }}
    .run-id {{ color: var(--muted); font-family: ui-monospace, SFMono-Regular, Consolas, monospace; }}
    .overview {{
      display: grid;
      grid-template-columns: minmax(0, 1.65fr) minmax(300px, .75fr);
      gap: 18px;
      align-items: start;
    }}
    .asset-panel, .proof-panel, .evidence {{
      border: 1px solid var(--line);
      border-radius: 6px;
      background: var(--surface);
    }}
    .asset-frame {{
      aspect-ratio: 1.66;
      display: grid;
      place-items: center;
      overflow: hidden;
      background: #eef1f2;
      border-bottom: 1px solid var(--line);
    }}
    .asset-frame img {{ width: 100%; height: 100%; object-fit: contain; }}
    .asset-meta {{ padding: 16px 18px; }}
    .asset-key {{ margin: 0; overflow-wrap: anywhere; font: 600 13px/1.5 ui-monospace, SFMono-Regular, Consolas, monospace; }}
    .proof-panel {{ padding: 18px; }}
    h2 {{ margin: 0 0 14px; font-size: 16px; }}
    .checks {{ list-style: none; padding: 0; margin: 0; }}
    .checks li {{
      min-height: 37px;
      display: flex;
      align-items: center;
      justify-content: space-between;
      gap: 16px;
      border-top: 1px solid #edf0f2;
    }}
    .checks li:first-child {{ border-top: 0; }}
    .pass {{ color: var(--green); }}
    .fail {{ color: var(--red); }}
    .evidence {{ margin-top: 18px; padding: 20px; }}
    .evidence-grid {{
      display: grid;
      grid-template-columns: repeat(3, minmax(0, 1fr));
      gap: 0;
      border-top: 1px solid var(--line);
      border-left: 1px solid var(--line);
    }}
    dl {{ margin: 0; padding: 15px; border-right: 1px solid var(--line); border-bottom: 1px solid var(--line); min-width: 0; }}
    dt {{ margin-bottom: 5px; color: var(--muted); font-size: 12px; text-transform: uppercase; }}
    dd {{ margin: 0; overflow-wrap: anywhere; }}
    code {{ font: 12px/1.5 ui-monospace, SFMono-Regular, Consolas, monospace; }}
    .rejects {{ width: 100%; border-collapse: collapse; }}
    .rejects th, .rejects td {{ padding: 11px 10px; border-bottom: 1px solid var(--line); text-align: left; vertical-align: top; }}
    .rejects th {{ color: var(--muted); font-size: 12px; font-weight: 650; }}
    .command {{
      display: grid;
      grid-template-columns: minmax(0, 1fr) auto;
      gap: 10px;
      align-items: center;
    }}
    .command code {{ display: block; padding: 11px 12px; background: #20282e; color: #f7f9fa; border-radius: 4px; overflow-x: auto; }}
    button {{
      min-height: 38px;
      border: 1px solid var(--teal);
      border-radius: 4px;
      background: var(--surface);
      color: var(--teal);
      padding: 0 14px;
      font: inherit;
      font-weight: 700;
      cursor: pointer;
    }}
    button:hover {{ background: #edf7f7; }}
    @media (max-width: 800px) {{
      .bar, main {{ width: min(100% - 20px, 680px); }}
      .title-row {{ display: block; }}
      .run-id {{ margin-top: 8px; overflow-wrap: anywhere; }}
      .overview {{ grid-template-columns: 1fr; }}
      .evidence-grid {{ grid-template-columns: 1fr; }}
      .command {{ grid-template-columns: 1fr; }}
      .asset-frame {{ aspect-ratio: 1.45; }}
      .rejects th:nth-child(2), .rejects td:nth-child(2) {{ display: none; }}
    }}
  </style>
</head>
<body>
  <header>
    <div class="bar">
      <div class="brand"><span class="brand-mark"></span><span>Generative S3 Origin</span></div>
      <div class="run-state">{"VERIFIED" if verified else "VERIFICATION FAILED"}</div>
    </div>
  </header>
  <main>
    <div class="title-row">
      <h1>Run proof</h1>
      <div class="run-id">{escape(run_id)}</div>
    </div>
    <section class="overview">
      <div class="asset-panel">
        <div class="asset-frame"><img src="{escape(asset_path)}" alt="Generated final asset"></div>
        <div class="asset-meta"><p class="asset-key">{escape(asset_key)}</p></div>
      </div>
      <aside class="proof-panel">
        <h2>Integrity checks</h2>
        <ul class="checks">{check_rows}</ul>
      </aside>
    </section>

    <section class="evidence">
      <h2>Run evidence</h2>
      <div class="evidence-grid">
        {_fact("B2 bucket", bucket)}
        {_fact("Final object", _text(b2.get("final_key")), code=True)}
        {_fact("Asset SHA-256", _text(hashes.get("asset_sha256")), code=True)}
        {_fact("Provider", _text(genblaze.get("provider")))}
        {_fact("Model", _text(genblaze.get("model")), code=True)}
        {_fact("Manifest", _text(genblaze.get("manifest_key")), code=True)}
        {_fact("Rule", _text(rule.get("id")))}
        {_fact("Winner", _text(quality.get("winner_candidate_id")))}
        {_fact("Dimensions", f'{_text(winner.get("width"))} x {_text(winner.get("height"))}')}
      </div>
    </section>

    <section class="evidence">
      <h2>Rejected candidates</h2>
      <table class="rejects">
        <thead><tr><th>Object</th><th>SHA-256</th></tr></thead>
        <tbody>{reject_rows}</tbody>
      </table>
    </section>

    <section class="evidence">
      <h2>Origin request</h2>
      <div class="command">
        <code id="curl-command">{escape(curl_command)}</code>
        <button type="button" id="copy-command">Copy curl</button>
      </div>
    </section>
  </main>
  <script>
    document.getElementById("copy-command").addEventListener("click", async (event) => {{
      await navigator.clipboard.writeText(document.getElementById("curl-command").textContent);
      event.currentTarget.textContent = "Copied";
    }});
  </script>
</body>
</html>"""


def _fact(label: str, value: str, *, code: bool = False) -> str:
    clean = escape(value)
    content = f"<code>{clean}</code>" if code else clean
    return f"<dl><dt>{escape(label)}</dt><dd>{content}</dd></dl>"


def _reject_rows(rejects: object) -> str:
    if not isinstance(rejects, list) or not rejects:
        return '<tr><td colspan="2">No rejected candidates</td></tr>'
    rows = []
    for item in rejects:
        entry = _mapping(item)
        rows.append(
            f"<tr><td><code>{escape(_text(entry.get('key')))}</code></td>"
            f"<td><code>{escape(_text(entry.get('sha256')))}</code></td></tr>"
        )
    return "".join(rows)


def _mapping(value: object) -> dict[str, object]:
    return value if isinstance(value, dict) else {}


def _text(value: object) -> str:
    return "" if value is None else str(value)

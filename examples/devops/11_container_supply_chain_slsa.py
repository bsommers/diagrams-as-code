"""A container image software supply chain with SBOM, signing, provenance and admission control (DEVOPS domain).

Source -> hermetic build -> image digest. The build also emits an SBOM and an in-toto
SLSA provenance statement. The signer (cosign, keyless: an OIDC identity gets a
short-lived Fulcio certificate and the signature is logged in the Rekor transparency
log) signs the image digest and attaches both attestations. Everything is pushed to
the registry. At deploy time an admission policy in the cluster refuses any image whose
signature, provenance level or SBOM does not meet policy; only a verified digest runs.
The strip at the bottom says what each SLSA build level adds and which stage supplies it.
Tool names are examples; the pattern is the same with other signers and policy engines.
"""
from __future__ import annotations

import sys
from pathlib import Path

from diagrams_as_code import Diagram, Style
from diagrams_as_code.output import render_all

INK = "#1F2F57"
BUILD = Style(fill="#DCEBFA", stroke=INK, stroke_width=1.3, font_size=12)
ATTEST = Style(fill="#FBEFCB", stroke=INK, stroke_width=1.3, font_size=12)
TRUST = Style(fill="#E2F0E0", stroke=INK, stroke_width=1.3, font_size=12)
POLICY = Style(fill="#E9DDF3", stroke=INK, stroke_width=1.3, font_size=12)
BAD = Style(fill="#F5C2C2", stroke=INK, stroke_width=1.3, font_size=12)
PLAIN = Style(fill="#FFFFFF", stroke=INK, stroke_width=1.3, font_size=12)
ARROW = {"routing": "orthogonal", "width": 1.5}


def diagram() -> Diagram:
    with Diagram("Container image supply chain: source to admission, with SLSA build levels", theme="paper") as diag:
        # ---- the pipeline, left to right
        src = diag.shape("**1 Source**\ngit commit (signed)", 150, 64, style=BUILD).at(40, 140)
        build = diag.shape("**2 Build**\nhermetic, ephemeral builder", 150, 64, style=BUILD).at(250, 140)
        image = diag.shape("**Image**\nsha256 digest", 150, 64, style=PLAIN).at(460, 140)
        sign = diag.shape("**4 Sign + attest**\ncosign keyless", 150, 64, style=ATTEST).at(670, 140)
        reg = diag.shape("**5 Registry**\nimage + signature\n+ attestations", 150, 64, style=TRUST).at(950, 140)

        sbom = diag.shape("**3a SBOM**\nSPDX / CycloneDX", 150, 56, style=ATTEST).at(460, 240)
        prov = diag.shape("**3b Provenance**\nin-toto, SLSA predicate", 150, 56, style=ATTEST).at(460, 330)
        oidc = diag.shape("Identity\nOIDC -> Fulcio cert", 150, 50, style=PLAIN).at(460, 30)
        rekor = diag.shape("Transparency log\nRekor", 150, 50, style=TRUST).at(950, 30)

        adm = diag.shape("**6 Admission policy**\nverify signature, provenance\n>= L3, SBOM present,\nno critical CVE", 190, 96, style=POLICY).at(930, 270)
        deploy = diag.shape("**7 Deploy**\nrun by digest only", 150, 56, style=TRUST).at(950, 430)
        deny = diag.shape("Rejected\nPod not created", 130, 56, style=BAD).at(1190, 290)

        src >> diag.edge("commit sha", **ARROW) >> build
        build >> diag.edge("push", **ARROW) >> image
        image >> diag.edge("digest", **ARROW) >> sign
        sign >> diag.edge("signature +\nattestations", **ARROW) >> reg
        build.anchor("bottom", 0.3) >> diag.edge(**ARROW) >> sbom.anchor("left", 0.5)
        build.anchor("bottom", 0.7) >> diag.edge(**ARROW) >> prov.anchor("left", 0.5)
        sbom.anchor("right", 0.5) >> diag.edge(**ARROW) >> sign.anchor("bottom", 0.3)
        prov.anchor("right", 0.5) >> diag.edge(**ARROW) >> sign.anchor("bottom", 0.7)
        oidc.anchor("right", 0.5) >> diag.edge("short-lived cert", style="dashed", **ARROW) >> sign.anchor("top", 0.3)
        sign.anchor("top", 0.8) >> diag.edge("log entry", style="dashed", **ARROW) >> rekor.anchor("left", 0.5)
        reg >> diag.edge("pull + verify", **ARROW) >> adm.anchor("top", 0.5)
        adm >> diag.edge("pass", color="#2E7D4F", **{k: v for k, v in ARROW.items() if k != "width"}, width=2.0) >> deploy
        adm.anchor("right", 0.5) >> diag.edge("fail", style="dashed", color="#B03060", **ARROW) >> deny

        # ---- SLSA build levels
        diag.text("SLSA build levels: what each adds, and the stage that supplies it", size=13).at(40, 520, anchor="left_center")
        levels = [
            ("**L1  provenance exists**", "Provenance says who built what from which\nsource (stage 3b). Unsigned, so it helps\nvisibility, not trust.", "#EAF2FB"),
            ("**L2  signed, hosted build**", "A hosted platform signs the provenance\n(stage 4) and the signature is logged. Edits\nafter the build are detectable.", "#D2E3F7"),
            ("**L3  hardened build**", "Isolated, ephemeral builder; signing keys not\nreachable by build steps (stage 2). Provenance\ncannot be forged. Admission requires L3 (6).", "#B9D3F1"),
        ]
        for i, (head, body, fill) in enumerate(levels):
            diag.shape(f"{head}\n{body}", 290, 100, style=Style(fill=fill, stroke=INK, stroke_width=1.3, font_size=12)).at(40 + i * 310, 550)
        diag.caption("**Figure 11:** A container image supply chain. Each stage adds evidence (SBOM, provenance, "
                     "signature) that the admission policy checks before the image may run. Tool names are examples.",
                     small_caps=True)
    return diag


def build_diagram(output_dir: Path | str = "examples/devops") -> Path:
    return render_all(diagram(), output_dir, "11_container_supply_chain_slsa")["svg"]


if __name__ == "__main__":
    dest = Path(sys.argv[1]) if len(sys.argv) > 1 else Path("examples/devops")
    build_diagram(dest)

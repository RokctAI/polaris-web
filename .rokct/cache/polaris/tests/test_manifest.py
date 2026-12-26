# Copyright (c) 2026 ROKCT INTELLIGENCE (PTY) LTD
#
# This program is free software: you can redistribute it and/or modify
# it under the terms of the GNU Affero General Public License as published
# by the Free Software Foundation, version 3.
#
# This program is distributed in the hope that it will be useful,
# but WITHOUT ANY WARRANTY; without even the implied warranty of
# MERCHANTABILITY or FITNESS FOR A PARTICULAR PURPOSE. See the
# GNU Affero General Public License for more details.
#
# You should have received a copy of the GNU Affero General Public License
# along with this program. If not, see <https://www.gnu.org/licenses/>.

"""Contract tests for polaris/nextjs's manifest and its landing.

Run from the repository root:

    python3 -m unittest discover -s polaris/nextjs/tests -v

The `app_type.polaris` block is the Polaris web app's landing (Ray,
2026-10-18: "redesign this landing page ... give it a loan calculator").
The things that must never silently drift: every install source exists;
every module a base_sdk registry imports in the SERVER render is
server-safe (no "use client" - the hero form, which the hero renders on
the client, is the one exception); every page section exports a `meta`
with its place in the page; every host file the landing imports is
declared in `requires`; the calculator's maths runs on the SDK's own NCR
engine; the footer advertises the manifest's version; and the copy
carries no placeholder. Stdlib only, the shape corporate/nextjs's
tests/test_manifest.py takes.
"""

import json
import os
import re
import subprocess
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
SDK_ROOT = os.path.abspath(os.path.join(HERE, os.pardir))
MANIFEST = os.path.join(SDK_ROOT, "manifest.json")
CHANGELOG = os.path.join(SDK_ROOT, "CHANGELOG.md")
TEMPLATES = os.path.join(SDK_ROOT, "templates")
LANDING = os.path.join(TEMPLATES, "components", "custom", "landing")
PRESETS = os.path.join(LANDING, "polaris-loan-presets.ts")
COPY = os.path.join(LANDING, "polaris-landing-config.ts")
THEME_SECTION = os.path.join(TEMPLATES, "components", "custom", "polaris-theme-section.tsx")
FOOTER_SECTION = os.path.join(TEMPLATES, "components", "custom", "polaris-footer-section.tsx")

PAGE_SECTIONS_TARGET = "components/custom/landing/page-sections.ts"
HERO_FORM_TARGET = "components/custom/landing/hero-form.ts"

ALIAS_IMPORT = re.compile(r"""from\s+["']@/([^"']+)["']""")
REPLACEMENT_IMPORT = re.compile(r"""import\(["']@/([^"']+)["']\)""")
PLACEHOLDER = re.compile(r"\[\[|TODO|lorem ipsum|\{\{", re.IGNORECASE)
CASH_LOAN_WORDS = re.compile(r"\b(quick cash|cash loans?|instant|payday|fast cash)\b", re.IGNORECASE)


def read(path):
    with open(path, "r", encoding="utf-8") as f:
        return f.read()


def is_client_module(source):
    """Whether the module's first statement is the "use client" directive:
    the licence block and any leading line comments are skipped first, so a
    comment that mentions the directive does not count."""
    rest = source.lstrip()
    while True:
        if rest.startswith("/*"):
            end = rest.find("*/")
            rest = rest[end + 2:].lstrip() if end >= 0 else ""
        elif rest.startswith("//"):
            newline = rest.find("\n")
            rest = rest[newline + 1:].lstrip() if newline >= 0 else ""
        else:
            break
    return rest.startswith('"use client"') or rest.startswith("'use client'")


class ManifestContract(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.manifest = json.loads(read(MANIFEST))
        cls.block = cls.manifest["app_type"]["polaris"]
        cls.installed = {}  # host path -> template source path
        for entry in cls.manifest["installs"] + cls.block["installs"]:
            cls.installed[entry["to"]] = os.path.join(SDK_ROOT, entry["from"])
        cls.requires = set(cls.manifest.get("requires", [])) | set(cls.block.get("requires", []))

    def source_for_host_path(self, host_path):
        """The template file an installed host path (without extension) comes
        from: a file install by name, or the matching file under a directory
        install (the top-level block installs whole directories)."""
        for candidate in (host_path + ".ts", host_path + ".tsx", host_path):
            if candidate in self.installed:
                return self.installed[candidate]
        for to, source in self.installed.items():
            if host_path.startswith(to + "/") and os.path.isdir(source):
                for candidate in (".ts", ".tsx", ""):
                    path = os.path.join(source, host_path[len(to) + 1:] + candidate)
                    if os.path.isfile(path):
                        return path
        return None

    def installs_host_path(self, host_path):
        """Whether this SDK writes `host_path` (without extension) itself."""
        return self.source_for_host_path(host_path) is not None

    def test_version_matches_changelog(self):
        version = self.manifest["version"]
        self.assertRegex(version, r"^\d+\.\d+\.\d+$")
        self.assertIn("## %s\n" % version, read(CHANGELOG))

    def test_every_install_source_exists(self):
        for entry in self.manifest["installs"] + self.block["installs"]:
            path = os.path.join(SDK_ROOT, entry["from"])
            self.assertTrue(os.path.exists(path), "missing install source: %s" % entry["from"])

    def test_every_landing_template_is_installed(self):
        sources = {os.path.relpath(p, SDK_ROOT) for p in self.installed.values()}
        for name in os.listdir(LANDING):
            rel = os.path.relpath(os.path.join(LANDING, name), SDK_ROOT)
            if os.path.isdir(os.path.join(LANDING, name)):
                # A directory of assets (1.8.1: fonts/polaris) is installed whole.
                covered = any(s == rel or s.startswith(rel + "/") for s in sources)
                self.assertTrue(covered, "%s is in templates but no install names it" % rel)
                continue
            self.assertIn(rel, sources, "%s is in templates but no install names it" % rel)

    def test_integration_ids_are_unique(self):
        ids = [re.search(r'id: "([^"]+)"', i["replacement"]).group(1) for i in self.block["integrations"]]
        self.assertEqual(len(ids), len(set(ids)), "duplicate registry ids: %s" % ids)

    def test_registry_entry_modules_are_installed_and_server_safe(self):
        for integration in self.block["integrations"]:
            match = REPLACEMENT_IMPORT.search(integration["replacement"])
            self.assertIsNotNone(match, integration["replacement"])
            source = self.source_for_host_path(match.group(1))
            self.assertIsNotNone(source, "%s is registered but not installed" % match.group(1))
            if integration["target"] == HERO_FORM_TARGET:
                self.assertTrue(is_client_module(read(source)), "the hero form holds the calculator's state")
                continue
            self.assertFalse(
                is_client_module(read(source)),
                "%s is imported in base's server render and must not be a client module" % source,
            )

    def test_every_page_section_exports_meta_with_an_order(self):
        for integration in self.block["integrations"]:
            if integration["target"] != PAGE_SECTIONS_TARGET:
                continue
            source = read(self.source_for_host_path(REPLACEMENT_IMPORT.search(integration["replacement"]).group(1)))
            self.assertIn("export const meta: PageSectionMeta", source)
            self.assertRegex(source, r"order:\s*-?\d+")
            self.assertIn("export default function", source)

    def test_theme_and_footer_are_frame_sections(self):
        theme = read(THEME_SECTION)
        self.assertIn("rootClass: POLARIS_ROOT_CLASS", theme)
        self.assertIn("frame: true", theme)
        self.assertRegex(theme, r"order:\s*-\d+")
        footer = read(FOOTER_SECTION)
        self.assertIn("frame: true", footer)
        self.assertIn("listPublicTerms", footer)
        self.assertIn("legalFooterLinks", footer)

    def test_client_halves_are_never_registry_entries(self):
        registered = set()
        for integration in self.block["integrations"]:
            if integration["target"] == HERO_FORM_TARGET:
                continue
            registered.add(self.source_for_host_path(REPLACEMENT_IMPORT.search(integration["replacement"]).group(1)))
        for entry in self.block["installs"]:
            path = os.path.join(SDK_ROOT, entry["from"])
            if path.endswith(".css") or os.path.isdir(path):
                continue
            if is_client_module(read(path)):
                self.assertNotIn(path, registered, "%s is a client module registered in a server registry" % entry["from"])

    def test_every_host_import_is_declared_in_requires(self):
        for entry in self.block["installs"]:
            path = os.path.join(SDK_ROOT, entry["from"])
            if path.endswith(".css") or os.path.isdir(path):
                continue
            for host_path in ALIAS_IMPORT.findall(read(path)):
                if self.installs_host_path(host_path):
                    continue
                candidates = {host_path, host_path + ".ts", host_path + ".tsx", host_path + "/index.ts"}
                self.assertTrue(
                    candidates & self.requires,
                    "%s imports @/%s, which neither this SDK installs nor requires names" % (entry["from"], host_path),
                )

    def test_fonts_are_bundled_not_fetched_from_google(self):
        """1.8.1: next/font/local over bundled woff2 files; the build makes no
        request to Google Fonts. Same variables, weights and styles as the
        next/font/google calls they replace."""
        for entry in self.manifest["installs"] + self.block["installs"]:
            path = os.path.join(SDK_ROOT, entry["from"])
            if os.path.isfile(path) and path.endswith((".ts", ".tsx", ".css")):
                self.assertNotRegex(read(path), r"""from\s+["']next/font/google["']""", entry["from"])
        fonts = read(os.path.join(LANDING, "polaris-fonts.ts"))
        self.assertIn('import localFont from "next/font/local";', fonts)
        for variable in ("--px-font-fraunces", "--px-font-manrope", "--px-font-inter", "--px-font-plex-mono"):
            self.assertIn('variable: "%s"' % variable, fonts)
        self.assertEqual(fonts.count('display: "swap"'), 4)
        self.assertIn('adjustFontFallback: "Times New Roman"', fonts)
        paths = re.findall(r'path: "\./(fonts/polaris/[^"]+\.woff2)",\s*weight: "([^"]+)",\s*style: "([^"]+)"', fonts)
        self.assertEqual(
            sorted((os.path.basename(p), w, s) for p, w, s in paths),
            [
                ("fraunces-wght-300-700-italic.woff2", "300 700", "italic"),
                ("fraunces-wght-300-700.woff2", "300 700", "normal"),
                ("ibm-plex-mono-400.woff2", "400", "normal"),
                ("ibm-plex-mono-500.woff2", "500", "normal"),
                ("inter-wght-400-700.woff2", "400 700", "normal"),
                ("manrope-wght-400-800.woff2", "400 800", "normal"),
            ],
        )
        for rel, _, _ in paths:
            with open(os.path.join(LANDING, rel), "rb") as f:
                self.assertEqual(f.read(4), b"wOF2", rel)
        licence = read(os.path.join(LANDING, "fonts", "polaris", "OFL.txt"))
        self.assertIn("SIL OPEN FONT LICENSE Version 1.1", licence)
        self.assertEqual(
            self.installed.get("components/custom/landing/fonts/polaris"),
            os.path.join(SDK_ROOT, "templates/components/custom/landing/fonts/polaris"),
        )

    def test_calculator_runs_on_the_sdk_ncr_engine(self):
        source = read(PRESETS)
        match = re.search(r"""from\s+["'](\.\./[^"']+ncr_calculator)["']""", source)
        self.assertIsNotNone(match, "the presets must import the SDK's own NCR engine by a relative path")
        engine = os.path.normpath(os.path.join(LANDING, match.group(1) + ".ts"))
        self.assertTrue(os.path.exists(engine), engine)
        self.assertTrue(self.installs_host_path("app/lib/lending/ncr_calculator"))
        for cap in ("NCR_MAX_INTEREST_RATE_SHORT_TERM", "NCR_MAX_SERVICE_FEE_PM", "NCR_VAT_RATE"):
            self.assertIn(cap, source)
        self.assertNotIn("framer-motion", read(os.path.join(LANDING, "polaris-loan-calculator.tsx")))

    def test_copy_carries_no_placeholder_and_no_slug(self):
        copy = read(COPY)
        self.assertIsNone(PLACEHOLDER.search(copy), "placeholder text in the landing copy")
        self.assertNotIn("polaris-web", copy)
        metadata = read(os.path.join(LANDING, "polaris-site-metadata.ts"))
        self.assertIn("POLARIS_BRAND_NAME", metadata)
        self.assertNotIn("PLATFORM_NAME", metadata)

    def test_brand_voice_is_lending_not_cash_loans(self):
        """Ray, 2026-10-31: Polaris reads as a lending institution, never as
        "just another cash loan". The brand lines speak of lending and
        credit; no cash-loan vocabulary anywhere in the landing's copy."""
        copy = read(COPY)
        metadata = read(os.path.join(LANDING, "polaris-site-metadata.ts"))
        brand = read(os.path.join(LANDING, "polaris-brand.ts"))
        for name, source in (("copy", copy), ("metadata", metadata), ("brand", brand)):
            self.assertIsNone(
                CASH_LOAN_WORDS.search(source), "cash-loan vocabulary in the landing %s" % name
            )
        self.assertIn('tagline: "Lending with the full cost shown first"', metadata)
        self.assertIn('heading: "Lending, with the lights on."', copy)
        self.assertIn('kicker: "Polaris lends for', copy)
        self.assertIn('POLARIS_MOTTO = "Your north star for credit."', brand)


class NotOpenWithoutALicence(unittest.TestCase):
    """1.17.0: the site offers credit only with the registered company and its
    NCR number (National Credit Act, sections 40, 52(5) and 76(3))."""

    LENDER = os.path.join(LANDING, "polaris-lender.ts")
    CUSTOM = os.path.join(TEMPLATES, "components", "custom")

    def answers(self, cases):
        script = "import { polarisLender } from %s;\nconsole.log(JSON.stringify(%s.map((c) => polarisLender(...c))));" % (
            json.dumps("file://" + self.LENDER), json.dumps(cases))
        done = subprocess.run(["node", "--experimental-strip-types", "--no-warnings", "--input-type=module", "-e", script],
                              capture_output=True, text=True, timeout=60)
        self.assertEqual(done.returncode, 0, done.stderr)
        return json.loads(done.stdout)

    def test_open_only_with_a_company_and_a_real_number(self):
        shut = [["", ""], ["Made Up (Pty) Ltd", ""], ["", "NCRCP12345"], ["Made Up (Pty) Ltd", "pending"],
                ["Made Up (Pty) Ltd", "NCRCP"], ["  ", "NCRCP12345"], ["Made Up (Pty) Ltd", "NCRDC12"]]
        self.assertEqual(self.answers(shut), [None] * len(shut))
        self.assertEqual(self.answers([[" Made Up (Pty) Ltd ", "ncrcp 12345"]]),
                         [{"company": "Made Up (Pty) Ltd", "ncr": "NCRCP12345"}])

    def test_no_number_is_written_down_in_the_sdk(self):
        for folder, _, names in os.walk(TEMPLATES):
            for name in names:
                if name.endswith((".ts", ".tsx", ".json")):
                    self.assertNotRegex(read(os.path.join(folder, name)), r"NCRCP ?\d", name)

    def test_what_offers_credit_is_shut(self):
        for name in ("why", "how-it-works", "costs", "faq", "cta"):
            code = read(os.path.join(self.CUSTOM, "polaris-%s-section.tsx" % name))
            self.assertRegex(code, r"return POLARIS_OPEN \? <.+ : null;", name)
            if "nav: []" not in code:
                self.assertRegex(code, r"nav: POLARIS_OPEN \? \[.+\] : \[\]", name)
        self.assertIn("auth: POLARIS_OPEN,", read(os.path.join(LANDING, "polaris-header-menu.ts")))
        self.assertIn("enabled: POLARIS_OPEN", read(os.path.join(self.CUSTOM, "polaris-auth", "polaris-register-config.ts")))
        self.assertIn("if (!POLARIS_OPEN) {", read(os.path.join(TEMPLATES, "app", "download", "[platform]", "route.ts")))
        self.assertIn('if (!mayApply(access?.licence)) redirect("/loans");', read(os.path.join(TEMPLATES, "app", "loans", "apply", "page.tsx")))
        for page in ("page.tsx", "layout.tsx"):
            self.assertIn("mayApply(access?.licence)", read(os.path.join(TEMPLATES, "app", "loans", page)))

    def test_nobody_applies_without_a_licence_or_an_answer(self):
        script = "import { mayApply } from %s;\nconsole.log(JSON.stringify([null, {}, { licensed: false }, { licensed: true }].map(mayApply)));" % (
            json.dumps("file://" + os.path.join(TEMPLATES, "app", "lib", "lending", "may-apply.ts")))
        for env, last in (({}, True), ({"NEXT_PUBLIC_LENDER_SITE": "1"}, False),
                          ({"NEXT_PUBLIC_LENDER_SITE": "1", "NEXT_PUBLIC_LENDER_COMPANY": "Made Up", "NEXT_PUBLIC_LENDER_NCR": "NCRCP1"}, True)):
            done = subprocess.run(["node", "--experimental-strip-types", "--no-warnings", "--input-type=module", "-e", script],
                                  capture_output=True, text=True, timeout=60, env=dict(os.environ, **env))
            self.assertEqual(json.loads(done.stdout), [False, False, False, last], done.stderr)

    def test_the_closed_words_offer_nothing(self):
        closed = read(self.LENDER).split("export const POLARIS_CLOSED", 1)[1]
        self.assertNotRegex(closed.lower(), r"loan|credit|lend|borrow|interest|%| r\d|soon")

    def test_the_number_stands_at_the_foot(self):
        for name in ("polaris-footer-section.tsx", "site-shell.tsx"):
            self.assertIn('{tx("registered credit provider")} {POLARIS_LENDER.ncr}', read(os.path.join(self.CUSTOM, name)))


class SiteCredit(unittest.TestCase):
    """Ray, 2026-10-31: every site's footer reads "(c) <year> <site> . Built with
    love by ROKCT". The row names the site, never the legal entity."""

    def test_footer_names_the_site_not_the_company(self):
        chrome = read(os.path.join(TEMPLATES, "components", "custom", "landing",
                                   "polaris-footer-chrome.ts"))
        self.assertNotIn("copyrightHolder", chrome)
        self.assertNotIn("LEGAL_COMPANY_NAME", chrome)
        self.assertIn("siteName: POLARIS_BRAND_NAME", chrome)


class BackToTopStyle(unittest.TestCase):
    """1.9.0 (Ray, 2026-10-31: the button must not look the same on every
    site): Polaris registers its own Back to top style at base_sdk 1.56.0's
    registry marker - the lime call-to-action pill labelled "Top" - and the
    style names Polaris' tokens rather than copying their values."""

    STYLE = os.path.join(TEMPLATES, "components", "custom", "landing", "polaris-back-to-top.ts")
    THEME = os.path.join(TEMPLATES, "components", "custom", "landing", "polaris-theme.css")

    @staticmethod
    def field(code, name):
        m = re.search(r"^\s+" + name + r': (?:"([^"]*)"|(\d+)),$', code, re.M)
        return None if not m else (m.group(1) if m.group(1) is not None else int(m.group(2)))

    def test_installed_and_registered_in_the_polaris_block(self):
        manifest = json.loads(read(MANIFEST))
        block = manifest["app_type"]["polaris"]
        installs = {e["from"]: e["to"] for e in block["installs"]}
        self.assertEqual(
            installs.get("templates/components/custom/landing/polaris-back-to-top.ts"),
            "components/custom/landing/polaris-back-to-top.ts",
        )
        hits = [i for i in block["integrations"]
                if i.get("target") == "components/custom/landing/back-to-top-style.ts"]
        self.assertEqual(len(hits), 1)
        self.assertEqual(hits[0]["placeholder"], "// @rokct-sdk-back-to-top-style-start")
        self.assertIn('import("@/components/custom/landing/polaris-back-to-top")', hits[0]["replacement"])
        self.assertIn("components/custom/landing/back-to-top-style.ts", block["requires"])

    def test_style_is_the_lime_pill(self):
        code = read(self.STYLE)
        self.assertTrue(code.lstrip().startswith("/*"), "licence header first")
        self.assertIn('import type { BackToTopConfig } from "@/components/custom/landing/back-to-top";', code)
        self.assertIn("export default POLARIS_BACK_TO_TOP;", code)
        self.assertEqual(self.field(code, "shape"), "pill-with-label")
        self.assertEqual(self.field(code, "icon"), "chevron-up")
        self.assertEqual(self.field(code, "label"), "Top")
        self.assertEqual(self.field(code, "radius"), "999px")
        self.assertEqual(self.field(code, "fontWeight"), 700)
        self.assertEqual(self.field(code, "duration"), "150ms")

    def test_every_colour_and_face_names_a_polaris_token(self):
        code = read(self.STYLE)
        css = read(self.THEME)
        for name, token in (("background", "--px-lime"), ("foreground", "--px-lime-ink"),
                            ("hoverBackground", "--px-lime-hover"), ("fontFamily", "--px-font-sans")):
            value = self.field(code, name)
            self.assertTrue(value and value.startswith("var(%s, " % token), "%s: %s" % (name, value))
            self.assertIn("%s:" % token, css, token)
        self.assertNotRegex(re.sub(r"//.*", "", code), r"#[0-9a-fA-F]{3,8}\b", "no colour value copied")


class OnceOffRepayment(unittest.TestCase):
    """1.9.1 (Ray, 2026-10-31: "we do once off i think it should lock other
    months"): the calculator opens on the one month and draws the Act's
    other terms locked - disabled, not removed - and the example month's
    loan is the default amount repaid once-off at the caps."""

    CALCULATOR = os.path.join(LANDING, "polaris-loan-calculator.tsx")

    def test_presets_default_to_once_off(self):
        presets = read(PRESETS)
        self.assertRegex(presets, r"defaultMonths: 1,")
        self.assertIn("export const MONTH_OPTIONS: readonly number[] = [1, 2, 3, 4, 5, 6];", presets)
        self.assertIn("export const ONCE_OFF_MONTHS = 1;", presets)
        self.assertIn("return months === ONCE_OFF_MONTHS;", presets)

    def test_other_months_are_drawn_locked(self):
        code = read(self.CALCULATOR)
        self.assertIn("useState<number>(ONCE_OFF_MONTHS)", code)
        self.assertIn("MONTH_OPTIONS.map(", code)
        self.assertIn("disabled={!open}", code)
        self.assertIn("{!open && <IconLock />}", code)
        self.assertNotIn("a month for {months} months", code)

    def test_example_month_is_the_once_off_repayment(self):
        # R3 000 for 30 days at the caps: R150 interest, R365 initiation,
        # R58,06 service (the engine's R60 / 31 a day), R63,46 VAT.
        copy = read(COPY)
        self.assertNotIn("3706.4", copy)
        self.assertIn("loan: 3636.52,", copy)
        self.assertIn('verdict: "Fits, with R9 863,48 to spare",', copy)
        self.assertAlmostEqual(20000 - 5000 - 1500 - 3636.52, 9863.48, places=2)


if __name__ == "__main__":
    unittest.main()

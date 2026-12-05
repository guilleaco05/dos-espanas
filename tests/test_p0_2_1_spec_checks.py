"""P0.2.1 - Verificacion de la especificacion spec-0.2.

NO prueban un motor (no existe). Hacen dos cosas:
  1. comprueban sobre el panel y los originales los hechos que sustentan cada
     hallazgo de la auditoria;
  2. comprueban propiedades algebraicas de las formulas propuestas, escritas
     aqui como referencia, solo con el estado 2025 y perturbaciones estaticas.

No calculan ningun anio futuro. Desde la Fase 1, las formulas contables (cuentas
nominales, ahorro operativo, ratios de gasto e ingresos en niveles) llaman a
`nucleo_contable`. La brecha y la cuna de IVA siguen siendo referencias locales:
pertenecen a fases no implementadas.

Uso:  python -m unittest discover -s tests -v
"""

from __future__ import annotations

import csv
import json
import math
import re
import sys
import unittest
from graphlib import CycleError, TopologicalSorter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from nucleo_contable import accounts, fiscal, schema  # noqa: E402

with (ROOT / "data/processed/core_v2/core_annual_wide.csv").open(encoding="utf-8") as fh:
    PANEL = {int(r["year"]): r for r in csv.DictReader(fh)}


def v(year: int, name: str) -> float:
    return float(PANEL[year][name])


Y = v(2025, "gdp_nominal_meur")
C = v(2025, "household_consumption_nominal_meur")
G = v(2025, "gov_consumption_nominal_meur")
IG = v(2025, "gov_investment_meur")
X = v(2025, "exports_nominal_meur")
M = v(2025, "imports_nominal_meur")
IP = v(2025, "gfcf_nominal_meur") - IG
EXIST = v(2025, "gross_capital_formation_nominal_meur") - v(2025, "gfcf_nominal_meur")
YD = v(2025, "household_disposable_income_meur")
BEN = v(2025, "gov_social_benefits_meur")
LF = v(2025, "labour_force_ths")
EMP = v(2025, "employment_ths")
U = 100 * v(2025, "unemployment_ths") / LF
KAPPA_C = Y / C


# --- formulas de referencia de spec-0.2 -------------------------------------
def gap_impulse_fraction(*, shock_d=0.0, m_x=0.0, s_x=0.0, g_x_dev=0.0) -> float:
    return (m_x * s_x * g_x_dev + shock_d) / 100


def nominal_accounts(pd=1.0, vat=1.0, energy=1.0, c=C) -> dict[str, float]:
    """Funcion real, con volumenes 2025 (salvo c); M cierra en volumen."""
    m = c + G + IP + IG + EXIST + X - Y
    volumes = accounts.DemandVolumes(c, G, IP, IG, EXIST, X, m)
    r = accounts.nominal_accounts(Y, volumes, accounts.Prices(pd, vat, energy),
                                  volume_tolerance=schema.SOURCE_TOLERANCE_MEUR)
    return {"G": r.government_consumption, "IG": r.government_investment, "IP": r.private_investment,
            "EXIST": r.inventories, "X": r.exports, "C": r.household_consumption, "M": r.imports,
            "gdp_by_demand": r.gdp_by_demand, "gdp_by_wedge": r.gdp}


def vat_wedge(z_pp: float, chi: float) -> float:
    return 1 + chi * KAPPA_C * z_pp / 100


def saving_rate(pc: float, c_real: float, yd_nominal: float) -> float:
    return accounts.operational_saving_indicator(
        real_consumption=c_real, consumption_price=pc,
        nominal_disposable_income=yd_nominal).operational_saving_indicator_pct


def spending(level_2025: float, x_2025: float, y_potential: float, price=1.0) -> float:
    """Calibra y aplica el ratio con las funciones reales (linea de consumo publico)."""
    lines = fiscal.ExpenditureLines(level_2025, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0)
    ratios = fiscal.calibrate_spending_ratios(
        lines, reference_pd=1.0, reference_potential=fiscal.potential_from_gap(Y, x_2025))
    return fiscal.expenditure_from_ratios(
        ratios, pd=price, potential=y_potential, unemployment_pct=U, reference_unemployment_pct=U,
        theta_ben=0.8, interest=0.0, extraordinary=0.0).government_consumption


def revenue_level(r_2025: float, base_ratio: float, elasticity: float) -> float:
    return fiscal.revenue_level(r_2025, base_ratio, 1.0, elasticity)


class P01Units(unittest.TestCase):
    def test_one_point_demand_shock_is_one_percent_gap(self) -> None:
        self.assertAlmostEqual(gap_impulse_fraction(shock_d=-1), -0.01)

    def test_external_term_is_100_times_smaller_than_spec_01(self) -> None:
        s_x = X / Y
        old = 0.4 * s_x * -1
        new = gap_impulse_fraction(m_x=0.4, s_x=s_x, g_x_dev=-1)
        self.assertAlmostEqual(old / new, 100)
        self.assertAlmostEqual(new, -0.0014591, places=6)


class P02Prices(unittest.TestCase):
    def test_two_nominal_identities_agree(self) -> None:
        for pd, vat, energy, c in [(1, 1, 1, C), (1.1, 1.018, 1.03, C * 0.9), (0.97, 0.99, 0.95, C)]:
            a = nominal_accounts(pd, vat, energy, c)
            self.assertAlmostEqual(a["gdp_by_demand"], a["gdp_by_wedge"], delta=0.2)

    def test_vat_does_not_revalue_non_consumption_items(self) -> None:
        base, shocked = nominal_accounts(), nominal_accounts(vat=vat_wedge(1, 0.7))
        for item in ("G", "IG", "IP", "EXIST", "X", "M"):
            self.assertEqual(base[item], shocked[item], item)
        self.assertGreater(shocked["C"], base["C"])

    def test_full_pass_through_price_content_equals_ex_ante_revenue(self) -> None:
        extra = nominal_accounts(vat=vat_wedge(1, 1.0))["gdp_by_wedge"] - nominal_accounts()["gdp_by_wedge"]
        self.assertAlmostEqual(extra, 0.01 * Y, delta=0.01)

    def test_vat_wedge_is_reversible(self) -> None:
        self.assertEqual(vat_wedge(0, 0.7), 1.0)

    def test_spec_01_single_deflator_did_revalue_exports(self) -> None:
        old_pi = 0.7 * 1 * KAPPA_C
        self.assertGreater(Y * old_pi / 100, 0.01 * Y)
        self.assertGreater(X * old_pi / 100, 7000)

    def test_imported_energy_leaves_gdp_deflator_unchanged(self) -> None:
        a = nominal_accounts(energy=1.05)
        self.assertAlmostEqual(a["gdp_by_demand"], nominal_accounts()["gdp_by_demand"], delta=0.2)


class P03Saving(unittest.TestCase):
    def test_two_definitions_differ_every_year(self) -> None:
        gaps = []
        for year in range(1995, 2026):
            official = 100 * v(year, "household_saving_meur") / v(year, "household_disposable_income_meur")
            operational = saving_rate(1.0, v(year, "household_consumption_nominal_meur"),
                                      v(year, "household_disposable_income_meur"))
            gaps.append(official - operational)
        self.assertGreater(min(gaps), 1.2)
        self.assertLess(max(gaps), 2.07)

    def test_2025_values(self) -> None:
        self.assertAlmostEqual(saving_rate(1.0, C, YD), 10.0535, places=4)
        self.assertAlmostEqual(100 * v(2025, "household_saving_meur") / YD, 11.9446, places=4)

    def test_real_consumption_must_be_inflated_before_dividing(self) -> None:
        c_chain = v(2025, "household_consumption_real_meur_clv20")
        price = C / c_chain
        self.assertAlmostEqual(saving_rate(price, c_chain, YD), saving_rate(1.0, C, YD))
        self.assertGreater(abs(saving_rate(1.0, c_chain, YD) - saving_rate(1.0, C, YD)), 10)

    def test_initial_correction_is_exactly_zero(self) -> None:
        s_ref = saving_rate(1.0, C, YD)
        self.assertEqual(0.2 * (saving_rate(1.0, C, YD) - s_ref) / 100, 0.0)


class P04Timing(unittest.TestCase):
    """Comprueban el grafo intra-anual DECLARADO en los documentos, no codigo."""

    @staticmethod
    def order(graph: dict[str, set[str]]) -> list[str]:
        return list(TopologicalSorter(graph).static_order())

    def test_spec_01_pension_impulse_was_circular(self) -> None:
        graph = {"x": {"z_pens_demanda"}, "z_pens_demanda": {"PENS", "potencial_nominal"},
                 "potencial_nominal": {"P"}, "P": {"pic"}, "pic": {"x"}, "PENS": set()}
        with self.assertRaises(CycleError):
            self.order(graph)

    def test_policy_amount_on_nominal_gdp_would_be_circular(self) -> None:
        graph = {"PIB_nom": {"C"}, "C": {"YD"}, "YD": {"IRPF"}, "IRPF": {"PIB_nom"}}
        with self.assertRaises(CycleError):
            self.order(graph)

    def test_spec_02_order_is_acyclic(self) -> None:
        graph = {"x": {"z_ef"}, "u": {"x"}, "pic": {"x"}, "V": {"z_ef"}, "PIB_d": {"pic"},
                 "BEN": {"PIB_d", "u"}, "IRPF": {"PIB_d", "BEN"}, "YD": {"IRPF", "BEN", "PIB_d"},
                 "C": {"YD", "V", "pic"}, "PIB_nom": {"C", "V", "PIB_d"}, "deuda": {"PIB_nom", "IRPF", "BEN"}}
        self.assertIn("deuda", self.order(graph))


class P05Fiscal(unittest.TestCase):
    def test_cofog_is_not_a_split_of_d62(self) -> None:
        self.assertGreater(v(2024, "cofog_social_protection_meur"), v(2024, "gov_social_benefits_meur"))

    def test_spec_01_benefit_formula_jumped_without_any_change(self) -> None:
        pensions = v(2024, "cofog_old_age_meur") / v(2024, "gdp_nominal_meur") * Y
        other = BEN - pensions
        self.assertAlmostEqual(other * 2 * (U - 10) / 100, 1140, delta=1)

    def test_static_replication_for_any_initial_gap(self) -> None:
        for x_2025 in (-0.01, 0.0, 0.02):
            potential = Y / (1 + x_2025)
            for name in ("gov_consumption_nominal_meur", "gov_investment_meur", "gov_social_benefits_meur",
                         "gov_subsidies_meur"):
                self.assertAlmostEqual(spending(v(2025, name), x_2025, potential), v(2025, name), places=6)
        self.assertEqual(1 + 0.8 * (U - U) / 100, 1.0)

    def test_revenue_and_expenditure_partitions_close(self) -> None:
        revenue = [v(2025, n) for n in ("gov_vat_meur", "gov_pit_meur", "gov_cit_meur", "gov_social_contributions_meur")]
        spend = [G, IG, BEN, v(2025, "gov_subsidies_meur"), v(2025, "gov_interest_meur")]
        other_revenue = v(2025, "gov_revenue_meur") - sum(revenue)
        other_spend = v(2025, "gov_expenditure_meur") - sum(spend)
        self.assertAlmostEqual(other_revenue, 172974, delta=1)
        self.assertAlmostEqual(other_spend, 44883, delta=1)
        balance = sum(revenue) + other_revenue - sum(spend) - other_spend
        self.assertAlmostEqual(balance, v(2025, "gov_net_lending_meur"), delta=0.5)

    def test_level_revenue_function_is_path_independent(self) -> None:
        self.assertEqual(revenue_level(100.0, 1.0, 2.0), 100.0)
        recursive_up = 100.0 * (1 + 2.0 * 0.10)
        recursive_back = recursive_up * (1 + 2.0 * (1 / 1.10 - 1))
        self.assertFalse(math.isclose(recursive_back, 100.0, abs_tol=0.5))


class P06LabourAndBridge(unittest.TestCase):
    def test_unrounded_unemployment_replicates_employment(self) -> None:
        self.assertAlmostEqual(LF * (1 - U / 100), EMP, places=6)
        self.assertGreater(abs(LF * (1 - 0.105) - EMP), 2.5)

    def test_bridge_year_inputs_do_not_exist(self) -> None:
        for name in ("labour_force_ths", "hours_per_worker", "population_65_plus", "gdp_real_meur_clv20"):
            self.assertEqual(PANEL[2026][name], "", name)

    def test_single_ages_end_in_2025_and_allow_15_74(self) -> None:
        cube = json.loads((ROOT / "data/raw/core/eurostat/eurostat_demo_pjan_ES.json").read_text(encoding="utf-8"))
        times = cube["dimension"]["time"]["category"]["index"]
        ages = cube["dimension"]["age"]["category"]["index"]
        self.assertEqual(max(times), "2025")

        def cell(age: str) -> float:
            flat = 0
            for dim, size in zip(cube["id"], cube["size"]):
                index = ages[age] if dim == "age" else times["2025"] if dim == "time" else 0
                flat = flat * size + index
            return cube["value"][str(flat)]

        population = sum(cell(f"Y{a}") for a in range(15, 75))
        self.assertEqual(population, 37745287)
        self.assertGreater(population, v(2025, "population_15_64"))


class SpecTextGuard(unittest.TestCase):
    """Evita que reaparezcan simbolos retirados en los bloques de ecuaciones."""

    def test_retired_symbols_absent_from_equation_blocks(self) -> None:
        spec = (ROOT / "docs/P0_2_MVP_MODEL_SPEC.md").read_text(encoding="utf-8")
        equations = "\n".join(re.findall(r"```text\n(.*?)```", spec, flags=re.S))
        for token in (r"\bPENS\b", r"z_pens", r"pi_IVA", r"\bDEF\b", r"\bPERM\b", r"\bP\[t", r"ahorro"):
            self.assertIsNone(re.search(token, equations), token)
        self.assertIn("impulso_pp[t] / 100", equations)


if __name__ == "__main__":
    unittest.main()

import pandas as pd


def interpolate_rate(tenor: float, curve_tenors: list[float], curve_rates: list[float]) -> float:
    if tenor <= curve_tenors[0]:
        return curve_rates[0]
    if tenor >= curve_tenors[-1]:
        return curve_rates[-1]
    for i in range(len(curve_tenors) - 1):
        t0, t1 = curve_tenors[i], curve_tenors[i + 1]
        if t0 <= tenor <= t1:
            r0, r1 = curve_rates[i], curve_rates[i + 1]
            w = (tenor - t0) / (t1 - t0)
            return r0 + w * (r1 - r0)
    return curve_rates[-1]


def main() -> None:
    curve_tenors = [1, 3, 6, 12]
    curve_rates = [0.02, 0.028, 0.035, 0.045]
    curve_df = pd.DataFrame({"TenorMonths": curve_tenors, "Rate": curve_rates})

    ids = list(range(1, 11))
    cashflow_tenor = [1, 2, 4, 5, 7, 8, 9, 10, 11, 12]
    cashflow_amt = [1000, 1200, 900, 1400, 1100, 1500, 1300, 1700, 1600, 2000]

    start_df = pd.DataFrame(
        {
            "ID": ids,
            "TenorMonths": cashflow_tenor,
            "Cashflow": cashflow_amt,
            "Reserve": [None] * len(ids),
        }
    )

    oracle_df = start_df.copy()
    reserves = []
    for tenor, cf in zip(cashflow_tenor, cashflow_amt):
        r = interpolate_rate(float(tenor), curve_tenors, curve_rates)
        reserves.append(cf * (1 + r))
    oracle_df["Reserve"] = reserves

    with pd.ExcelWriter("/task/spreadsheet.ods", engine="odf") as writer:
        start_df.to_excel(writer, sheet_name="Cashflows", index=False)
        curve_df.to_excel(writer, sheet_name="Curve", index=False)
    with pd.ExcelWriter("/task/oracle.ods", engine="odf") as writer:
        oracle_df.to_excel(writer, sheet_name="Cashflows", index=False)
        curve_df.to_excel(writer, sheet_name="Curve", index=False)


if __name__ == "__main__":
    main()

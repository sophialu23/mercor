import pandas as pd


def main() -> None:
    names = ["Ava", "Ben", "Cara", "Dion", "Elle", "Finn", "Gia", "Hugo"]
    credit = [780, 640, 710, 690, 760, 620, 700, 675]
    income = [85, 50, 72, 66, 80, 48, 70, 62]
    stability = [90, 72, 80, 75, 88, 70, 82, 78]

    start_df = pd.DataFrame(
        {
            "Name": names,
            "CreditScore": credit,
            "IncomeScore": income,
            "StabilityScore": stability,
            "FinalScore": [None] * len(names),
        }
    )

    oracle_df = start_df.copy()
    oracle_df["FinalScore"] = (
        0.5 * oracle_df["CreditScore"]
        + 0.3 * oracle_df["IncomeScore"]
        + 0.2 * oracle_df["StabilityScore"]
    )

    with pd.ExcelWriter("/task/spreadsheet.ods", engine="odf") as writer:
        start_df.to_excel(writer, sheet_name="Applicants", index=False)
    with pd.ExcelWriter("/task/oracle.ods", engine="odf") as writer:
        oracle_df.to_excel(writer, sheet_name="Applicants", index=False)


if __name__ == "__main__":
    main()

import pandas as pd


def main() -> None:
    principal = [1000, 800, 1200, 1500, 900, 1100, 1300, 1400, 1600, 1700]
    interest = [100, 70, 120, 140, 90, 110, 115, 130, 150, 155]

    start_df = pd.DataFrame(
        {
            "Principal": principal,
            "Interest": interest,
            "Total": [None] * len(principal),
        }
    )
    oracle_df = pd.DataFrame(
        {
            "Principal": principal,
            "Interest": interest,
            "Total": [p + i for p, i in zip(principal, interest)],
        }
    )

    with pd.ExcelWriter("/task/spreadsheet.ods", engine="odf") as writer:
        start_df.to_excel(writer, sheet_name="Sheet1", index=False)
    with pd.ExcelWriter("/task/oracle.ods", engine="odf") as writer:
        oracle_df.to_excel(writer, sheet_name="Sheet1", index=False)


if __name__ == "__main__":
    main()

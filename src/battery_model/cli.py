import argparse
from pathlib import Path

from battery_model.data import load_battery, load_prices, slice_period
from battery_model.optimiser import optimise
from battery_model.results import plot_sample, summarise


def main() -> None:
    parser = argparse.ArgumentParser(description="Battery dispatch across two markets")
    parser.add_argument("--prices", type=Path, default=Path("data/market_prices.xlsx"))
    parser.add_argument("--battery", type=Path, default=Path("data/battery_parameters.xlsx"))
    parser.add_argument("--start", help="start date, e.g. 2018-01-01")
    parser.add_argument("--end", help="end date (not included), e.g. 2019-01-01")
    parser.add_argument("--window", default="7D", help="length of each solve window")
    parser.add_argument("--output", type=Path, default=Path("outputs"))
    args = parser.parse_args()

    prices = load_prices(args.prices)
    if args.start or args.end:
        prices = slice_period(prices, args.start or prices.index[0], args.end or "2100-01-01")
    battery = load_battery(args.battery)

    schedule = optimise(prices, battery, window=args.window)
    summary = summarise(schedule, prices, battery)

    args.output.mkdir(parents=True, exist_ok=True)
    schedule.to_csv(args.output / "schedule.csv")
    summary.to_csv(args.output / "summary.csv")
    plot_sample(schedule, prices, args.output / "sample_dispatch.png")

    print(summary.to_string())
    print(f"\nTotal profit: £{schedule['profit_gbp'].sum():,.0f}")
    print(f"Results saved in {args.output}/")


if __name__ == "__main__":
    main()
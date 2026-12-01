# Battery Dispatch Model

Python package that decides when a battery should charge and discharge in two
electricity markets to maximise profit, using the 2018-2020 price data provided.

## Approach

I modelled the problem as a mixed-integer linear program using PuLP with the HiGHS
solver. Time is split into half hours. Market 1 can change every half hour, while a
Market 2 position is fixed for the whole hour. The total charge or discharge across
both markets can't go above the battery's power limit, and a binary variable stops
it from charging and discharging at the same time. I track the state of charge
every half hour, including efficiency losses, so the same energy can't be sold
twice. To keep the run time low I solve one week at a time and pass the final state
of charge to the next week, so the full three years run in about 2 minutes.

## Setup

Python 3.10 or newer.

```bash
python -m venv .venv
source .venv/bin/activate          # Windows: .venv\Scripts\activate
pip install -e ".[dev]"
```

## Run

```bash
battery-model                                        # full period
battery-model --start 2018-01-01 --end 2018-02-01    # one month only
battery-model --help
```

Input files are read from `data/` and results are saved in `outputs/`:

- `schedule.csv`: power in each market, state of charge and profit for every half hour
- `summary.csv`: profit and number of cycles per year
- `sample_dispatch.png`: plot of the first 3 days

Tests: `pytest`

## Results

| Year | Market 1 (£) | Market 2 (£) | Total (£) | Cycles |
|---|---:|---:|---:|---:|
| 2018 | -114,921 | 182,745 | 67,824 | 971 |
| 2019 | -103,867 | 168,691 | 64,823 | 1,176 |
| 2020 | -78,418 | 155,768 | 77,350 | 1,324 |
| Total | | | 209,998 | 3,472 |

![Sample dispatch](outputs/sample_dispatch.png)

Most of the profit comes from buying in Market 1 and selling in Market 2, which
is usually more expensive at the peaks. That's why Market 1 shows a loss by itself.

The battery does around 1,150 cycles a year, so it would hit the 5,000 cycle limit
in about 4.3 years. With roughly £65k a year of profit after fixed costs, it would
take around 7.7 years to pay back the £500k capex. So just maximising profit uses
the battery too much. A next step would be adding a degradation cost per MWh
(around £25/MWh, i.e. capex / 5,000 cycles) to the objective.

## Assumptions

- The parameters file lists the charging and discharging "efficiency" as 0.05,
  which reads as the energy lost, so I used an efficiency of 0.95.
- The battery starts empty.
- Each week is solved knowing all of that week's prices in advance.
- Degradation, lifetime and costs aren't part of the optimisation, they're only
  used in the analysis above.

## Structure

```
src/battery_model/
├── battery.py     # battery parameters
├── data.py        # loads and cleans the Excel data
├── optimiser.py   # optimisation model
├── results.py     # summary and plot
└── cli.py         # command line entry point
tests/
```
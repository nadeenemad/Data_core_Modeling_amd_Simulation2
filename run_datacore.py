"""Run the baseline DataCore experiments and save CSV outputs."""
import pandas as pd
from simulation import SimulationConfig, run_simulation
from metrics import print_summary

def main():
    all_metrics = []
    for servers in (1, 3):
        result = run_simulation(SimulationConfig(
            lam=4.0, mu=6.0, c=servers, T=1000.0, seed=42
        ))
        print(f"\n=== M/M/{servers} ===")
        print_summary(result["metrics"])
        all_metrics.append(result["metrics"])
        pd.DataFrame(result["requests"]).to_csv(
            f"requests_mm{servers}.csv", index=False
        )
        pd.DataFrame(result["events"]).to_csv(
            f"events_mm{servers}.csv", index=False
        )

    pd.DataFrame(all_metrics).to_csv("comparison_results.csv", index=False)
    print("\nSaved request logs, event logs, and comparison_results.csv")

if __name__ == "__main__":
    main()

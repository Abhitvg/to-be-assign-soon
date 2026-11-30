import argparse
from pathlib import Path

from .evaluate import evaluate
from .features import extract_session_features, load_events

def main():
    parser = argparse.ArgumentParser(description="Run participant-grouped behavioural event baselines.")
    parser.add_argument("--input", required=True, help="CSV event export from an approved collection protocol")
    parser.add_argument("--output", required=True, help="Directory for derived features and metrics")
    parser.add_argument("--test-size", type=float, default=0.25)
    parser.add_argument("--seed", type=int, default=42)
    args = parser.parse_args()

    output = Path(args.output)
    output.mkdir(parents=True, exist_ok=True)
    events = load_events(args.input)
    features = extract_session_features(events)
    features.to_csv(output / "session_features.csv", index=False)
    metrics = evaluate(features, output, test_size=args.test_size, random_state=args.seed)
    print(f"Processed {metrics['dataset']['sessions']} sessions from {metrics['dataset']['participants']} participants.")
    print(f"Metrics written to {output / 'metrics.json'}")

if __name__ == "__main__":
    main()

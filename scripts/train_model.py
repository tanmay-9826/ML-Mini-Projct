from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from cinematch.model import train_and_save


if __name__ == "__main__":
    metrics = train_and_save()
    print("\nCineMatch classifier trained successfully")
    print(f"Dataset source : {metrics['source']}")
    print(f"Training rows  : {metrics['training_rows']}")
    print(f"Test rows      : {metrics['test_rows']}")
    print(f"Accuracy       : {metrics['accuracy']:.4f}")
    print(f"Macro F1       : {metrics['f1_macro']:.4f}")
    print("Model saved to models/classifier.joblib")

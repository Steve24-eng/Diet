import os
import sys
import pandas as pd
import numpy as np

# Add project root to path
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from digital_diet_project import model

def verify():
    print("--- Verifying Gradient Boosting Models ---")
    try:
        # Mock plt.show to prevent blocking
        import matplotlib.pyplot as plt
        plt.show = lambda: None
        
        # Run training
        model.train_models()
        
        print("\n✅ Gradient Boosting Models Trained Successfully.")
        print(f"Regression Model Type: {type(model.reg_model)}")
        print(f"Classification Model Type: {type(model.clf)}")
        
    except Exception as e:
        print(f"❌ Verification Failed: {e}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    verify()

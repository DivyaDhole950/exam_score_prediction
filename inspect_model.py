import pickle
import pandas as pd
import sklearn

print(f"Sklearn version: {sklearn.__version__}")

files = ['model.pkl', 'scaler.pkl', 'encoder.pkl']
for f in files:
    try:
        with open(f, 'rb') as file:
            obj = pickle.load(file)
            print(f"\nLoaded {f}: {type(obj)}")
            if hasattr(obj, 'feature_names_in_'):
                print(f"Features: {obj.feature_names_in_}")
            if hasattr(obj, 'n_features_in_'):
                print(f"N Features: {obj.n_features_in_}")
            if hasattr(obj, 'categories_'):
                print(f"Categories: {obj.categories_}")
            if hasattr(obj, 'classes_'):
                print(f"Classes: {obj.classes_}")
    except Exception as e:
        print(f"Error loading {f}: {e}")

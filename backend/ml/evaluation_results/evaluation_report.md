# PlantDoc AI — MobileNetV2 Evaluation Report

- **Accuracy**: 20.17%
- **Weighted F1 Score**: 18.30%
- **Macro F1 Score**: 18.20%
- **Evaluated Checkpoint**: `mobilenet_v2_plantdoc.pt`
- **Test Samples**: 119

## Per-Class Classification Report

```
                                 precision    recall  f1-score   support

             Apple___Apple_Scab       0.17      0.33      0.22         3
              Apple___Black_Rot       0.00      0.00      0.00         3
       Apple___Cedar_Apple_Rust       0.33      0.33      0.33         3
                Apple___Healthy       0.25      0.25      0.25         4
          Grape___Black_Measles       1.00      0.50      0.67         4
              Grape___Black_Rot       0.00      0.00      0.00         3
                Grape___Healthy       0.00      0.00      0.00         4
            Grape___Leaf_Blight       0.33      0.25      0.29         4
            Maize___Common_Rust       1.00      0.50      0.67         4
         Maize___Gray_Leaf_Spot       0.27      0.75      0.40         4
                Maize___Healthy       0.00      0.00      0.00         4
   Maize___Northern_Leaf_Blight       0.00      0.00      0.00         3
          Potato___Early_Blight       0.33      0.33      0.33         3
               Potato___Healthy       0.33      0.25      0.29         4
           Potato___Late_Blight       0.00      0.00      0.00         4
   Rice___Bacterial_Leaf_Blight       0.14      0.33      0.20         3
              Rice___Brown_Spot       0.00      0.00      0.00         3
                 Rice___Healthy       0.00      0.00      0.00         3
              Rice___Leaf_Blast       0.00      0.00      0.00         4
        Tomato___Bacterial_Spot       0.67      0.67      0.67         3
          Tomato___Early_Blight       0.20      0.25      0.22         4
               Tomato___Healthy       0.00      0.00      0.00         3
           Tomato___Late_Blight       0.17      0.25      0.20         4
             Tomato___Leaf_Mold       0.00      0.00      0.00         4
          Tomato___Mosaic_Virus       0.14      0.25      0.18         4
    Tomato___Septoria_Leaf_Spot       0.00      0.00      0.00         4
          Tomato___Spider_Mites       0.25      0.25      0.25         4
           Tomato___Target_Spot       0.00      0.00      0.00         4
Tomato___Yellow_Leaf_Curl_Virus       0.00      0.00      0.00         4
             Wheat___Brown_Rust       0.40      0.67      0.50         3
                Wheat___Healthy       0.00      0.00      0.00         3
         Wheat___Powdery_Mildew       0.17      0.25      0.20         4
               Wheat___Septoria       0.10      0.25      0.14         4

                       accuracy                           0.20       119
                      macro avg       0.19      0.20      0.18       119
                   weighted avg       0.19      0.20      0.18       119

```

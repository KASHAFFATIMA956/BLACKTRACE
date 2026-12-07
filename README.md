# BLACKTRACE

**Machine Learning-Based Phishing URL Detection Using SVM and KNN**

## Project Overview

BLACKTRACE is a machine learning-based cybersecurity application designed to detect phishing URLs using Support Vector Machine (SVM) and K-Nearest Neighbors (KNN).

The application uses FastAPI for the backend and HTML, CSS, and JavaScript for the frontend.

The system performs binary URL classification:

- **NORMAL** — URL classified as non-phishing.
- **PHISHING** — URL classified as phishing.

BLACKTRACE analyzes URL patterns without visiting websites or accessing their content.

## Key Features

- Real-time URL classification
- SVM and KNN-based prediction
- Binary classification: NORMAL or PHISHING
- Model confidence score
- Individual SVM and KNN probabilities
- Weighted ensemble prediction
- Threat feature analysis
- Optional VirusTotal reputation lookup
- Model accuracy visualization
- Confusion matrix visualization
- Dataset distribution analysis
- X and Y component analysis
- Separate model performance dashboard
- Copyable analysis reports

## Technologies Used

| Technology | Purpose |
|---|---|
| Python | Backend and machine learning |
| FastAPI | REST API development |
| HTML | Frontend structure |
| CSS | User interface styling |
| JavaScript | Frontend functionality |
| Scikit-learn | Machine learning algorithms |
| NumPy | Numerical calculations |
| Joblib | Trained model storage |
| Matplotlib | Performance graphs |
| Streamlit | Separate performance dashboard |
| TF-IDF | Feature extraction |
| Truncated SVD | Dimensionality reduction |

## Machine Learning Algorithms

### Support Vector Machine (SVM)

SVM classifies URLs by identifying a decision boundary between normal and phishing URL feature vectors.

- Feature extraction: Character n-gram TF-IDF
- Ensemble weight: 80%
- Test accuracy: 95.80%

### K-Nearest Neighbors (KNN)

KNN classifies URLs by comparing their numerical feature representations with nearby labeled training samples.

- Feature extraction: SVD-reduced and normalized TF-IDF
- Feature dimensions: 64
- Ensemble weight: 20%
- Test accuracy: 86.65%

### Weighted Ensemble

The final prediction combines both model probabilities:

Combined Risk = (0.80 × SVM Probability) + (0.20 × KNN Probability)

Decision threshold: 0.55

- Risk greater than or equal to 0.55: PHISHING
- Risk below 0.55: NORMAL

## Dataset Information

The project uses existing Kaggle dataset files supplied with the project.

- kaggle_train.pkl: 64,000 original training rows
- kaggle_test.pkl: 16,000 testing rows
- char_vocab.pkl: Character vocabulary

The original Kaggle dataset identity has not been independently verified.

### Dataset Distribution After Training Preprocessing

| Dataset | Samples |
|---|---:|
| Training | 49,140 |
| Validation | 12,473 |
| Testing | 16,000 |
| Total | 77,613 |

Repeated and conflicting training URLs are removed before training. Training and validation samples are separated by hostname.

## X and Y Components

| Component | Description |
|---|---|
| X | Extracted URL input features |
| Y | Actual classification labels |
| X_train | Training input features |
| Y_train | Training target labels |
| X_test | Testing input features |
| Y_test | Actual testing labels |
| Y_pred | Model-generated predictions |

### Target Classes

- 0 = NORMAL
- 1 = PHISHING

## Feature Extraction

BLACKTRACE uses character n-gram TF-IDF to convert URL patterns into numerical feature vectors.

The model extracts character sequences ranging from two to five characters.

| Feature Type | Example |
|---|---|
| Bigram | lo, og, gi, in |
| Trigram | log, ogi, gin |
| Four-gram | logi, ogin |
| Five-gram | login |

These are illustrative n-gram examples. The complete trained feature vocabulary is stored in the trained vectorizer.

URL preprocessing uses the lowercased hostname, path, and query without the HTTP or HTTPS scheme.

For KNN, Truncated SVD reduces the feature vectors to 64 dimensions before normalization and classification.

## Model Evaluation

### Accuracy Comparison

| Model | Accuracy |
|---|---:|
| SVM | 95.80% |
| KNN | 86.65% |
| Combined Model | 95.68% |
| Combined Model on Unseen Training Hosts | 93.44% |

### Confusion Matrix

| Component | SVM | KNN | Combined |
|---|---:|---:|---:|
| True Negative | 7867 | 7296 | 7915 |
| False Positive | 217 | 788 | 169 |
| False Negative | 455 | 1348 | 522 |
| True Positive | 7461 | 6568 | 7394 |
| Total Samples | 16000 | 16000 | 16000 |

### Combined Model Performance

| Metric | Result |
|---|---:|
| Accuracy | 95.68% |
| Precision | 97.77% |
| Recall | 93.41% |
| F1 Score | 95.54% |
| False Positive Rate | 2.09% |
| ROC-AUC | 99.21% |
| Correct Predictions | 15,309 |
| Incorrect Predictions | 691 |

The evaluation results are based on saved model metrics in `models/metrics.json`.

## Project Workflow

1. User enters a URL.
2. The frontend sends the URL to the FastAPI backend.
3. The backend validates and preprocesses the URL.
4. Character n-gram TF-IDF features are extracted.
5. SVM calculates the phishing probability.
6. KNN calculates the phishing probability using reduced feature vectors.
7. Both probabilities are combined using weighted ensemble logic.
8. The combined risk is compared with the decision threshold.
9. The frontend displays NORMAL or PHISHING.
10. Confidence scores and available feature contributions are displayed.

## Installation and Setup

### Step 1: Open Project Directory

```powershell
D:
cd D:\BLACKTRACE_Latest_Runnable_Project
```

### Step 2: Create Virtual Environment

```powershell
py -m venv .venv
```

### Step 3: Activate Virtual Environment

```powershell
.\.venv\Scripts\Activate.ps1
```

### Step 4: Install Dependencies

```powershell
python -m pip install -r requirements.txt
```

### Step 5: Run BLACKTRACE

```powershell
python -m uvicorn backend.main:app --reload --port 8002
```

Open the application in your browser:

http://127.0.0.1:8002/

Do not directly open the index.html file because the frontend and static assets are served through FastAPI.

## Model Performance Dashboard

BLACKTRACE provides a separate Streamlit-based performance dashboard through `blacktrace_performance.py`.

The dashboard is designed to display:

- Accuracy comparison graph
- SVM confusion matrix
- KNN confusion matrix
- Combined model confusion matrix
- Dataset distribution
- X and Y components
- Feature extraction information
- Model evaluation metrics

### Install Dashboard Dependencies

```powershell
python -m pip install streamlit matplotlib joblib scikit-learn
```

### Run Performance Dashboard

Open a separate terminal in the project directory and activate the virtual environment.

```powershell
.\.venv\Scripts\Activate.ps1
```

```powershell
python -m streamlit run blacktrace_performance.py --server.port 8501
```

Dashboard URL:

http://localhost:8501/

The performance dashboard reads saved evaluation metrics without retraining the models.

## Application Ports

| Service | Port | URL |
|---|---:|---|
| BLACKTRACE Application | 8002 | http://127.0.0.1:8002 |
| FastAPI Documentation | 8002 | http://127.0.0.1:8002/docs |
| Performance Dashboard | 8501 | http://localhost:8501 |

## API Endpoints

| Method | Endpoint | Purpose |
|---|---|---|
| POST | /api/analyze | Analyze a URL |
| GET | /api/health | Check backend status |
| GET | /docs | Interactive API documentation |

### Example API Request

```json
{
  "url": "https://www.google.com"
}
```

The API response includes the classification verdict, confidence score, SVM probability, KNN probability, combined risk, optional reputation lookup, and available SVM feature contributions.

The frontend maps the backend's `Safe` verdict to NORMAL and `Phishing` to PHISHING.

## Model Retraining

The trained model bundle is stored in:

`models/classifiers.joblib`

To retrain both machine learning models:

```powershell
python -m models.train_improved
```

## Testing

```powershell
python -m pytest -q
```

## Security and Privacy

- The application does not visit submitted URLs.
- URLs are analyzed using machine learning features.
- Only trusted model and dataset files should be loaded.
- Optional VirusTotal API credentials must be stored in the `.env` file.
- API keys must never be exposed in frontend code or committed to GitHub.
- VirusTotal reputation lookup requires internet connectivity.
- Local machine learning prediction does not require an external AI API.

## Known Limitations

- URL-only classification cannot guarantee website safety.
- False-positive and false-negative predictions may occur.
- Model confidence is a statistical estimate.
- Overlapping URLs and domains in the supplied training and testing datasets may make headline accuracy optimistic.
- Unseen-host evaluation is a subset analysis, not a fully independent benchmark.
- Feature contribution scores explain the linear SVM decision, not the complete ensemble.
- Older PDF, PPTX, and WebM assets should not be used as evidence of the current model's measured performance.

## Future Enhancements

- Larger and regularly updated phishing datasets
- Independent domain-disjoint evaluation
- Improved detection of previously unseen phishing patterns
- Model performance dashboard integration into the main interface
- Scan history and downloadable reports
- Browser extension integration

## Conclusion

BLACKTRACE demonstrates how classical supervised machine learning algorithms can be applied to phishing URL detection.

By combining SVM, KNN, character n-gram TF-IDF, dimensionality reduction, and weighted ensemble prediction, the system achieves a reported test accuracy of 95.68% on the supplied evaluation dataset.
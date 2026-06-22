# ₹500 Counterfeit Currency Detector

## Overview
A computer vision system that detects counterfeit ₹500 notes by verifying 5 RBI security features.

## Tech Stack
- Python + Flask + OpenCV
- Web interface for easy testing

## How It Works
1. Upload a ₹500 note image
2. System checks 5 security features
3. Each feature passes/fails with score
4. Final verdict: GENUINE or SUSPECTED COUNTERFEIT

## Results
- Genuine notes: 5/5 features pass (80-100% confidence)
- Counterfeit notes: Failed features trigger alert

## Run Locally
```bash
pip install flask opencv-python numpy pillow
python app.py
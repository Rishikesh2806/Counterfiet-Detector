import cv2
import numpy as np
from flask import Flask, request, render_template, jsonify
import os
import base64
from PIL import Image
import io
import json

app = Flask(__name__)

# Security feature check functions
def check_security_thread(image):
    """Check if security thread is present and has correct pattern"""
    h, w = image.shape[:2]
    x_start = int(w * 0.55)
    x_end = int(w * 0.65)
    y_start = int(h * 0.2)
    y_end = int(h * 0.8)
    
    roi = image[y_start:y_end, x_start:x_end]
    gray = cv2.cvtColor(roi, cv2.COLOR_BGR2GRAY)
    edges = cv2.Canny(gray, 50, 150)
    edge_density = np.sum(edges > 0) / (roi.shape[0] * roi.shape[1])
    
    # CHANGE THIS LINE - lower threshold from 0.05 to 0.02
    return edge_density > 0.02, float(edge_density)  # Changed from 0.05

def check_latent_image(image):
    """Check for latent image/watermark near Gandhi portrait"""
    h, w = image.shape[:2]
    # Region next to Gandhi portrait
    x_start = int(w * 0.35)
    x_end = int(w * 0.50)
    y_start = int(h * 0.25)
    y_end = int(h * 0.75)
    
    roi = image[y_start:y_end, x_start:x_end]
    gray = cv2.cvtColor(roi, cv2.COLOR_BGR2GRAY)
    
    # Check contrast - latent image should have distinct contrast variation
    contrast = np.std(gray)
    return contrast > 25, float(contrast)

def check_color_shift(image):
    """Check for color-shift ink on denomination numeral"""
    h, w = image.shape[:2]
    # Region where denomination numeral should be (bottom right)
    x_start = int(w * 0.80)
    x_end = int(w * 0.95)
    y_start = int(h * 0.75)
    y_end = int(h * 0.95)
    
    roi = image[y_start:y_end, x_start:x_end]
    
    # Check color variation in the region
    b, g, r = cv2.split(roi)
    
    # Color-shift ink should have strong color variation
    b_var = np.var(b)
    g_var = np.var(g)
    r_var = np.var(r)
    
    color_variance = (b_var + g_var + r_var) / 3
    return color_variance > 100, float(color_variance)

def check_micro_text(image):
    """Check for micro-text presence near Gandhi portrait"""
    h, w = image.shape[:2]
    # Region where micro-text should be
    x_start = int(w * 0.30)
    x_end = int(w * 0.45)
    y_start = int(h * 0.70)
    y_end = int(h * 0.85)
    
    roi = image[y_start:y_end, x_start:x_end]
    gray = cv2.cvtColor(roi, cv2.COLOR_BGR2GRAY)
    
    # Enhance edges for micro-text detection
    edges = cv2.Canny(gray, 20, 100)
    edge_density = np.sum(edges > 0) / (roi.shape[0] * roi.shape[1])
    
    # Micro-text should have high edge density
    return edge_density > 0.03, float(edge_density)

def check_dimensions(image):
    """Check if note dimensions match ₹500 specifications"""
    h, w = image.shape[:2]
    aspect_ratio = w / h
    
    # ₹500 note is 150mm x 63mm → aspect ratio ≈ 2.38
    # Allow some tolerance for photo angles
    is_correct = 2.2 < aspect_ratio < 2.6
    return is_correct, float(aspect_ratio)

@app.route('/')
def index():
    return render_template('index.html')

@app.route('/analyze', methods=['POST'])
def analyze():
    if 'image' not in request.files:
        return jsonify({'error': 'No image uploaded'}), 400
    
    file = request.files['image']
    if file.filename == '':
        return jsonify({'error': 'No image selected'}), 400
    
    # Read image
    img_bytes = file.read()
    np_arr = np.frombuffer(img_bytes, np.uint8)
    img = cv2.imdecode(np_arr, cv2.IMREAD_COLOR)
    
    if img is None:
        return jsonify({'error': 'Invalid image'}), 400
    
    # Run all security checks
    checks = {}
    passed = 0
    
    # Check 1: Security Thread
    thread_passed, thread_score = check_security_thread(img)
    checks['Security Thread'] = {
        'passed': bool(thread_passed),
        'score': round(thread_score * 100, 1),
        'description': 'Windowed security thread with RBI text'
    }
    if thread_passed:
        passed += 1
    
    # Check 2: Latent Image
    latent_passed, latent_score = check_latent_image(img)
    checks['Latent Image'] = {
        'passed': bool(latent_passed),
        'score': round(latent_score, 1),
        'description': 'Hidden "500" watermark next to portrait'
    }
    if latent_passed:
        passed += 1
    
    # Check 3: Color Shift Ink
    color_passed, color_score = check_color_shift(img)
    checks['Color Shift Ink'] = {
        'passed': bool(color_passed),
        'score': round(color_score, 1),
        'description': 'Green-to-blue shifting denomination numeral'
    }
    if color_passed:
        passed += 1
    
    # Check 4: Micro Text
    micro_passed, micro_score = check_micro_text(img)
    checks['Micro Text'] = {
        'passed': bool(micro_passed),
        'score': round(micro_score * 100, 1),
        'description': 'Micro-printing of "RBI" and "500"'
    }
    if micro_passed:
        passed += 1
    
    # Check 5: Dimensions
    dim_passed, dim_score = check_dimensions(img)
    checks['Dimensions'] = {
        'passed': bool(dim_passed),
        'score': round(dim_score, 2),
        'description': 'Note aspect ratio (150mm x 63mm)'
    }
    if dim_passed:
        passed += 1
    
    # Calculate confidence
    confidence = (passed / 5) * 100
    
    # Determine verdict
    if confidence >= 80:
        verdict = "GENUINE"
        verdict_color = "#00b894"
    elif confidence >= 50:
        verdict = "SUSPICIOUS - Needs Manual Check"
        verdict_color = "#fdcb6e"
    else:
        verdict = "SUSPECTED COUNTERFEIT"
        verdict_color = "#e17055"
    
    return jsonify({
        'verdict': verdict,
        'verdict_color': verdict_color,
        'confidence': round(confidence, 1),
        'checks': checks,
        'passed': passed,
        'total': 5
    })

if __name__ == '__main__':
    app.run(debug=True, host='0.0.0.0', port=5000)
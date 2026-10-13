"""Central navigation registry for independently addressable DIP features."""
from dataclasses import dataclass


@dataclass(frozen=True)
class Feature:
    category: str
    title: str
    description: str


_ROWS = {
"Basic Image Operations": ["Image Loading and Information", "Image Resizing", "Image Cropping and ROI", "Image Rotation", "Image Flip", "Image Translation", "Image Transpose", "Image Addition", "Image Subtraction", "Image Averaging and Blending", "Bitwise AND", "Bitwise OR", "Bitwise XOR", "Bitwise NOT"],
"Intensity Transformations": ["Image Negative", "Log Transformation", "Inverse Log Transformation", "Gamma Correction", "Piecewise Linear Transformation", "Contrast Stretching", "Gray-Level Slicing", "Bit-Plane Slicing", "Brightness Adjustment", "Contrast Adjustment"],
"Image Enhancement": ["Image Sharpening", "Local Contrast Enhancement", "Brightness and Contrast Enhancement"],
"Histogram Processing": ["Histogram Visualization", "Histogram Equalization", "Adaptive Histogram Equalization (CLAHE)", "Histogram Comparison", "RGB Channel Histograms", "Grayscale Histogram Analysis"],
"Spatial Filtering": ["Mean Filtering", "Gaussian Filtering", "Median Filtering", "Bilateral Filtering", "Laplacian Filtering", "Low-Pass Spatial Filtering", "High-Pass Spatial Filtering", "Image Smoothing Comparison"],
"Edge Detection": ["Sobel Edge Detection", "Prewitt Edge Detection", "Roberts Edge Detection", "Laplacian Edge Detection", "Canny Edge Detection", "Gradient Magnitude", "Gradient Direction"],
"Thresholding & Segmentation": ["Global Thresholding", "Adaptive Thresholding", "Otsu Thresholding", "K-Means Segmentation", "Region-Based Segmentation", "Binary Mask Operations", "Connected Components"],
"Morphological Operations": ["Erosion", "Dilation", "Opening", "Closing", "Morphological Gradient", "Top-Hat Transformation", "Black-Hat Transformation"],
"Frequency-Domain Processing": ["Discrete Fourier Transform (DFT)", "Magnitude Spectrum Visualization", "Phase Spectrum Visualization", "Ideal Low-Pass Filter", "Ideal High-Pass Filter", "Butterworth Low-Pass Filter", "Butterworth High-Pass Filter", "Gaussian Low-Pass Filter", "Gaussian High-Pass Filter", "Notch Filtering", "Frequency-Domain Filtering Comparison"],
"Transform Analysis": ["Discrete Cosine Transform (DCT)", "Inverse DCT", "Walsh-Hadamard Transform", "Inverse Walsh-Hadamard Transform", "Haar Wavelet Transform", "Wavelet Subband Visualization", "Transform Coefficient Analysis"],
"Color Image Processing": ["RGB Channel Separation", "RGB-to-Grayscale Conversion", "BGR-to-RGB Conversion Utility", "RGB-to-HSV Conversion", "HSV Channel Separation", "Color Histogram Analysis", "Color Enhancement", "Color-Space Comparison"],
"Texture Analysis": ["GLCM Texture Analysis"], "Image Compression": ["Run-Length Encoding (RLE)", "RLE Decoding and Reconstruction", "Compression Statistics", "DCT-Based Compression Demonstration", "Compression Quality Comparison"],
"Noise Generation & Reduction": ["Gaussian Noise Generation", "Salt-and-Pepper Noise Generation", "Mean-Based Denoising", "Median-Based Denoising", "Gaussian Denoising", "Bilateral Denoising", "Denoising Comparison"],
"Image Restoration": ["Image Restoration Overview"], "Image Analysis & Measurement": ["Image Loading and Information", "Connected Components"], "Batch Processing": ["Batch Processing"], "Export & Reports": ["Export Results"]}

FEATURES = tuple(Feature(category, title, f"Dedicated workspace for {title.lower()}.") for category, titles in _ROWS.items() for title in titles)

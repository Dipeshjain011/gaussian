# DIP Studio feature and source inventory

## Uploaded script inventory

The prompt names `dip2-*`, `dip28.py`–`dip31.py`, `eight.py`, `elven.py`, `hist.py`, `i.py`, `ii.py`, `iii.py`, `iiii.py`, `iiiii.py`, `iiiiii.py`, and `iiiiiii.py`. None of those files are present in the supplied project tree, so their operations cannot be identified or honestly mapped. The files present in `image_processing/` are the project's original restoration algorithms, not uploaded toolkit scripts.

| Source script | Detected operation | Sidebar category | Dedicated page | Implementation status |
|---|---|---|---|---|
| `image_processing/preprocessing.py` | Image read, Gaussian blur, Gaussian noise | Gaussian Blur Restoration | Gaussian Blur Restoration | Existing, retained |
| `image_processing/gaussian_degradation.py` | Gaussian PSF and OTF | Gaussian Blur Restoration / Frequency Analysis | Existing research pages | Existing, retained |
| `image_processing/inverse_filter.py` | Stabilized inverse restoration | Gaussian Blur Restoration | Gaussian Blur Restoration | Existing, retained |
| `image_processing/wiener_filter.py` | Wiener deconvolution and noise-only Wiener | Gaussian Blur Restoration | Gaussian Blur Restoration | Existing, retained |
| `image_processing/frequency_domain.py` | FFT, spectra, reconstruction | Frequency-Domain Processing | Existing frequency page; toolkit spectrum page | Existing, retained |
| `image_processing/dip_operations.py` | Traditional spatial, intensity, morphology, edge, color operations | Various | Dedicated registered toolkit pages | New; handlers exist for subset (see below) |

## Working toolkit operation pages

Image negative, resizing, rotation, flip, transpose, brightness/contrast adjustment, gamma correction, contrast stretching, mean/Gaussian/median/bilateral filtering, Laplacian and Sobel edge detection, Canny, global/Otsu thresholding, histogram equalization, CLAHE, erosion/dilation/opening/closing/gradient/top-hat/black-hat, RGB channel view, grayscale and HSV conversion, magnitude spectrum display, and reproducible Gaussian noise generation.

Every registry entry opens an individual page. Entries not listed above are planned in navigation but show an explicit unavailable-handler message when Apply is used. Navigation presence is not represented as completed processing functionality.

## Pending

Arithmetic/multiple-image operations, ROI editing, adaptive thresholding, Prewitt/Roberts, segmentation, full frequency filter family, inverse transforms and wavelet/DCT analysis, full GLCM, RLE/compression metrics, salt-and-pepper noise, processing history and batch execution need their specific algorithms and validation before they can be marked implemented. No named external upload scripts were available to map.

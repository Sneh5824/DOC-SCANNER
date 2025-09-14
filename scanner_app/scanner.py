import cv2
import numpy as np
import os
import tempfile

# Define a custom exception for clear error handling
class DocumentNotFoundError(Exception):
    """Custom exception raised when no document contour is found in the image."""
    pass

def reorder(myPoints):
    """
    Reorders the 4 corner points of a contour for perspective transform.
    Orders them as: top-left, top-right, bottom-left, bottom-right.
    (This function is from your utlis.py)
    """
    myPoints = myPoints.reshape((4, 2))
    myPointsNew = np.zeros((4, 1, 2), dtype=np.int32)
    add = myPoints.sum(1)
    myPointsNew[0] = myPoints[np.argmin(add)]
    myPointsNew[3] = myPoints[np.argmax(add)]
    diff = np.diff(myPoints, axis=1)
    myPointsNew[1] = myPoints[np.argmin(diff)]
    myPointsNew[2] = myPoints[np.argmax(diff)]
    return myPointsNew

def biggestContour(contours):
    """
    Finds the largest quadrilateral contour from a list of contours.
    (This function is from your utlis.py)
    """
    biggest = np.array([])
    max_area = 0
    for i in contours:
        area = cv2.contourArea(i)
        if area > 5000: # Filter out small noise
            peri = cv2.arcLength(i, True)
            approx = cv2.approxPolyDP(i, 0.02 * peri, True)
            if area > max_area and len(approx) == 4:
                biggest = approx
                max_area = area
    return biggest, max_area

def process_image(image_path):
    """
    This is the main function that adapts the logic from your Main.py.
    It takes an image file path, processes it, and returns the result.
    """
    # --- 1. Image Preparation ---
    heightImg, widthImg = 640, 480
    img = cv2.imread(image_path)
    if img is None:
        raise ValueError(f"Could not read image from path: {image_path}")
    
    img = cv2.resize(img, (widthImg, heightImg))
    imgGray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
    imgBlur = cv2.GaussianBlur(imgGray, (5, 5), 1)
    
    # --- 2. Edge Detection (replaces trackbars with fixed values) ---
    imgThreshold = cv2.Canny(imgBlur, 75, 200)
    kernel = np.ones((5, 5))
    imgDial = cv2.dilate(imgThreshold, kernel, iterations=2)
    imgThreshold = cv2.erode(imgDial, kernel, iterations=1)

    # --- 3. Find Contours ---
    contours, _ = cv2.findContours(imgThreshold, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
    biggest, maxArea = biggestContour(contours)

    # --- 4. Process if a document is found ---
    if biggest.size != 0:
        biggest = reorder(biggest)
        pts1 = np.float32(biggest)
        pts2 = np.float32([[0, 0], [widthImg, 0], [0, heightImg], [widthImg, heightImg]])
        matrix = cv2.getPerspectiveTransform(pts1, pts2)
        imgWarpColored = cv2.warpPerspective(img, matrix, (widthImg, heightImg))

        # --- 5. Final Image Enhancement ---
        # Crop a small border to remove edge artifacts
        imgWarpColored = imgWarpColored[20:imgWarpColored.shape[0] - 20, 20:imgWarpColored.shape[1] - 20]
        imgWarpColored = cv2.resize(imgWarpColored, (widthImg, heightImg))

        # Convert to grayscale and enhance contrast for a clean "scanned" look
        imgWarpGray = cv2.cvtColor(imgWarpColored, cv2.COLOR_BGR2GRAY)
        sharpen_kernel = np.array([[-1,-1,-1], [-1,9,-1], [-1,-1,-1]])
        sharpened_img = cv2.filter2D(imgWarpGray, -1, sharpen_kernel)
        final_image = cv2.convertScaleAbs(sharpened_img, alpha=1.2, beta=0)
    
    else:
        # If no document is found, raise our custom error
        raise DocumentNotFoundError("No document contour was found in the image.")

    # --- 6. Save the Result to a Temporary File ---
    base_filename = os.path.basename(image_path)
    filename, _ = os.path.splitext(base_filename)
    output_filename = f"{filename}_scanned.jpg"
    
    # Use a cross-platform temporary directory (works on Windows, Mac, Linux)
    temp_dir = tempfile.gettempdir()
    temp_output_path = os.path.join(temp_dir, output_filename)
    
    cv2.imwrite(temp_output_path, final_image)
    
    return temp_output_path, output_filename
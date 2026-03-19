"""
OCR Service
PaddleOCR integration for extracting text from invoices and weighbridge slips.
"""

import os
import tempfile
from pathlib import Path
from typing import Any

from pdf2image import convert_from_path
from PIL import Image

# PaddleOCR import with lazy initialization
_ocr_instance = None


def get_ocr_instance():
    """Lazy initialization of PaddleOCR to avoid loading at import time."""
    global _ocr_instance
    if _ocr_instance is None:
        from paddleocr import PaddleOCR
        _ocr_instance = PaddleOCR(
            use_angle_cls=True,
            lang="en",
            use_gpu=False,
            show_log=False,
            det_db_thresh=0.3,
            det_db_box_thresh=0.5,
            rec_batch_num=6,
        )
    return _ocr_instance


class OCRService:
    """Service for extracting text from documents using PaddleOCR."""
    
    def __init__(self):
        self.supported_extensions = {".pdf", ".png", ".jpg", ".jpeg"}
    
    def _validate_file(self, file_path: str) -> None:
        """Validate file exists and is supported."""
        if not os.path.exists(file_path):
            raise FileNotFoundError(f"File not found: {file_path}")
        
        ext = Path(file_path).suffix.lower()
        if ext not in self.supported_extensions:
            raise ValueError(f"Unsupported file type: {ext}")
    
    def _pdf_to_images(self, pdf_path: str) -> list[str]:
        """Convert PDF pages to temporary image files."""
        images = convert_from_path(pdf_path, dpi=200)
        temp_paths = []
        
        for i, image in enumerate(images):
            temp_file = tempfile.NamedTemporaryFile(
                suffix=".png",
                delete=False,
                prefix=f"ocr_page_{i}_"
            )
            image.save(temp_file.name, "PNG")
            temp_paths.append(temp_file.name)
        
        return temp_paths
    
    def extract_text(self, file_path: str) -> tuple[str, float]:
        """
        Extract text from a document file.
        
        Args:
            file_path: Path to PDF or image file
            
        Returns:
            Tuple of (extracted_text, average_confidence)
        """
        self._validate_file(file_path)
        
        ext = Path(file_path).suffix.lower()
        temp_files = []
        
        try:
            # Convert PDF to images if needed
            if ext == ".pdf":
                image_paths = self._pdf_to_images(file_path)
                temp_files = image_paths
            else:
                image_paths = [file_path]
            
            # Process each image with OCR
            ocr = get_ocr_instance()
            all_text = []
            all_confidences = []
            
            for img_path in image_paths:
                result = ocr.ocr(img_path, cls=True)
                
                if result and result[0]:
                    for line in result[0]:
                        if line and len(line) >= 2:
                            text = line[1][0]  # Extracted text
                            confidence = line[1][1]  # Confidence score
                            all_text.append(text)
                            all_confidences.append(confidence)
            
            # Combine text and calculate average confidence
            combined_text = "\n".join(all_text)
            avg_confidence = sum(all_confidences) / len(all_confidences) if all_confidences else 0.0
            
            return combined_text, avg_confidence
            
        finally:
            # Clean up temporary files
            for temp_file in temp_files:
                if os.path.exists(temp_file):
                    os.remove(temp_file)
    
    def extract_with_layout(self, file_path: str) -> tuple[list[dict[str, Any]], float]:
        """
        Extract text with bounding box coordinates for table detection.
        
        Args:
            file_path: Path to PDF or image file
            
        Returns:
            Tuple of (list of {text, bbox, confidence}, average_confidence)
        """
        self._validate_file(file_path)
        
        ext = Path(file_path).suffix.lower()
        temp_files = []
        
        try:
            # Convert PDF to images if needed
            if ext == ".pdf":
                image_paths = self._pdf_to_images(file_path)
                temp_files = image_paths
            else:
                image_paths = [file_path]
            
            ocr = get_ocr_instance()
            results = []
            all_confidences = []
            
            for page_num, img_path in enumerate(image_paths):
                result = ocr.ocr(img_path, cls=True)
                
                if result and result[0]:
                    for line in result[0]:
                        if line and len(line) >= 2:
                            bbox = line[0]  # Bounding box coordinates
                            text = line[1][0]
                            confidence = line[1][1]
                            
                            results.append({
                                "page": page_num + 1,
                                "text": text,
                                "bbox": bbox,
                                "confidence": confidence,
                            })
                            all_confidences.append(confidence)
            
            avg_confidence = sum(all_confidences) / len(all_confidences) if all_confidences else 0.0
            
            return results, avg_confidence
            
        finally:
            for temp_file in temp_files:
                if os.path.exists(temp_file):
                    os.remove(temp_file)
    
    def detect_tables(self, file_path: str) -> list[list[list[str]]]:
        """
        Attempt to detect and extract table structures from document.
        
        Uses bounding box clustering to identify rows and columns.
        
        Args:
            file_path: Path to document
            
        Returns:
            List of tables, where each table is a list of rows,
            and each row is a list of cell values
        """
        results, _ = self.extract_with_layout(file_path)
        
        if not results:
            return []
        
        # Group by approximate Y coordinate (rows)
        # This is a simplified clustering approach
        y_tolerance = 20  # pixels
        
        # Sort by Y coordinate (top of bounding box)
        sorted_results = sorted(results, key=lambda r: r["bbox"][0][1])
        
        rows = []
        current_row = []
        current_y = None
        
        for item in sorted_results:
            y = item["bbox"][0][1]  # Top-left Y coordinate
            
            if current_y is None:
                current_y = y
                current_row.append(item)
            elif abs(y - current_y) <= y_tolerance:
                current_row.append(item)
            else:
                # New row
                if current_row:
                    # Sort row by X coordinate (left to right)
                    current_row.sort(key=lambda r: r["bbox"][0][0])
                    rows.append([r["text"] for r in current_row])
                current_row = [item]
                current_y = y
        
        # Don't forget the last row
        if current_row:
            current_row.sort(key=lambda r: r["bbox"][0][0])
            rows.append([r["text"] for r in current_row])
        
        # Return as single table (could be enhanced to detect multiple tables)
        return [rows] if rows else []


# Singleton instance
ocr_service = OCRService()

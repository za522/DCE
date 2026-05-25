import os
import sys
import uuid
import yaml
from typing import Dict, Any, List, Tuple

try:
    import numpy as np
except ImportError:
    pass

# Global variables for lazy loading
_SAM3_MODEL = None
_SAM3_PROCESSOR = None
_CURRENT_BACKEND = None

def check_sam3_available(settings: Dict[str, Any]) -> Tuple[bool, str]:
    """Check if SAM 3 can be loaded based on current settings and environment."""
    sam3_config = settings.get("sam3", {})
    if not sam3_config.get("enabled", False):
        return False, "SAM 3 is disabled in settings.yaml."
        
    backend = sam3_config.get("backend", "meta_official")
    
    try:
        import torch
    except ImportError:
        return False, "PyTorch is not installed."

    if backend == "meta_official":
        repo_path = sam3_config.get("repo_path")
        if repo_path and os.path.exists(repo_path):
            if repo_path not in sys.path:
                sys.path.insert(0, repo_path)
        try:
            from sam3.model_builder import build_sam3_image_model
            from sam3.model.sam3_image_processor import Sam3Processor
            return True, "Meta Official backend is available."
        except ImportError as e:
            return False, f"Could not import Meta SAM 3 modules: {e}"
            
    elif backend == "huggingface_transformers":
        try:
            import transformers
            from transformers import Sam3Model, Sam3Processor
            return True, "Hugging Face Transformers backend is available."
        except ImportError as e:
            return False, f"Could not import Hugging Face Transformers SAM 3 modules: {e}"
            
    else:
        return False, f"Unknown backend: {backend}"

def load_sam3_model(settings: Dict[str, Any]):
    """Lazy-load the SAM 3 model for the configured backend."""
    global _SAM3_MODEL, _SAM3_PROCESSOR, _CURRENT_BACKEND
    
    backend = settings.get("sam3", {}).get("backend", "meta_official")
    
    if _SAM3_MODEL is not None and _SAM3_PROCESSOR is not None and _CURRENT_BACKEND == backend:
        return _SAM3_MODEL, _SAM3_PROCESSOR
        
    is_available, msg = check_sam3_available(settings)
    if not is_available:
        raise RuntimeError(msg)
        
    import torch
    device = settings.get("sam3", {}).get("device", "cuda")
    if device == "cuda" and not torch.cuda.is_available():
        if getattr(torch.backends, 'mps', None) and torch.backends.mps.is_available():
            device = "mps"
        else:
            device = "cpu"
    elif device == "mps" and not (getattr(torch.backends, 'mps', None) and torch.backends.mps.is_available()):
        device = "cpu"
        
    checkpoint_path = settings.get("sam3", {}).get("checkpoint_path")
    
    try:
        if backend == "meta_official":
            from sam3.model_builder import build_sam3_image_model
            from sam3.model.sam3_image_processor import Sam3Processor
            if checkpoint_path and os.path.exists(checkpoint_path):
                _SAM3_MODEL = build_sam3_image_model(checkpoint=checkpoint_path)
            else:
                _SAM3_MODEL = build_sam3_image_model()
            _SAM3_MODEL.to(device)
            _SAM3_PROCESSOR = Sam3Processor(_SAM3_MODEL)
            
        elif backend == "huggingface_transformers":
            from transformers import Sam3Model, Sam3Processor
            model_id = checkpoint_path if checkpoint_path else "facebook/sam3-vit-base" # using a standard ID, user configures if different
            _SAM3_MODEL = Sam3Model.from_pretrained(model_id)
            _SAM3_MODEL.to(device)
            _SAM3_PROCESSOR = Sam3Processor.from_pretrained(model_id)
            
        _CURRENT_BACKEND = backend
    except Exception as e:
        raise RuntimeError(f"Failed to load SAM 3 model via {backend}: {e}")
        
    return _SAM3_MODEL, _SAM3_PROCESSOR

def mask_to_bbox(mask: 'np.ndarray') -> List[float]:
    rows = np.any(mask, axis=1)
    cols = np.any(mask, axis=0)
    if not np.any(rows) or not np.any(cols):
        return [0.0, 0.0, 0.0, 0.0]
    y1, y2 = np.where(rows)[0][[0, -1]]
    x1, x2 = np.where(cols)[0][[0, -1]]
    return [float(x1), float(y1), float(x2 - x1), float(y2 - y1)]

def mask_to_polygon(mask: 'np.ndarray') -> List[List[float]]:
    try:
        import cv2
        mask_uint8 = (mask * 255).astype(np.uint8)
        contours, _ = cv2.findContours(mask_uint8, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
        polygons = []
        for contour in contours:
            if contour.shape[0] >= 3:
                polygons.append(contour.flatten().tolist())
        return polygons
    except ImportError:
        return []

def run_sam3_image(image_path: str, prompts: List[str], settings: Dict[str, Any]) -> List[Dict[str, Any]]:
    from PIL import Image
    import numpy as np
    import torch
    
    model, processor = load_sam3_model(settings)
    backend = _CURRENT_BACKEND
    
    sam3_config = settings.get("sam3", {})
    score_threshold = sam3_config.get("score_threshold", 0.35)
    max_detections = sam3_config.get("max_detections_per_image", 10)
    device = next(model.parameters()).device
    
    try:
        image = Image.open(image_path).convert("RGB")
    except Exception as e:
        print(f"Error loading image {image_path}: {e}")
        return []
        
    all_proposals = []
    
    if backend == "meta_official":
        state = processor.set_image(image)
        for prompt in prompts:
            try:
                output = processor.set_text_prompt(state=state, prompt=prompt)
                if not output: continue
                masks = output.get("masks", [])
                boxes = output.get("boxes", [])
                scores = output.get("scores", [])
                if hasattr(masks, "cpu"): masks = masks.cpu().numpy()
                if hasattr(boxes, "cpu"): boxes = boxes.cpu().numpy()
                if hasattr(scores, "cpu"): scores = scores.cpu().numpy()
                
                for i in range(len(scores)):
                    score = float(scores[i])
                    if score < score_threshold: continue
                    proposal = {"prompt": prompt, "score": score, "box": None, "segmentation": None, "backend": backend}
                    if i < len(masks):
                        mask = masks[i]
                        if len(mask.shape) == 3 and mask.shape[0] == 1: mask = mask[0]
                        proposal["box"] = mask_to_bbox(mask)
                        proposal["segmentation"] = mask_to_polygon(mask)
                    if i < len(boxes) and boxes[i] is not None:
                        b = boxes[i]
                        if len(b) == 4:
                            proposal["box"] = [float(b[0]), float(b[1]), float(b[2]-b[0]), float(b[3]-b[1])]
                    if proposal["box"] and proposal["box"][2] > 0 and proposal["box"][3] > 0:
                        all_proposals.append(proposal)
            except Exception as e:
                print(f"Meta SAM 3 error on prompt '{prompt}': {e}")
                
    elif backend == "huggingface_transformers":
        for prompt in prompts:
            try:
                inputs = processor(images=image, text=prompt, return_tensors="pt").to(device)
                with torch.no_grad():
                    outputs = model(**inputs)
                
                # HF SAM3 outputs usually contain iou_scores and pred_masks.
                # Assuming HF Sam3ImageProcessor post_process method:
                results = processor.post_process_masks(outputs.pred_masks, inputs["original_sizes"], inputs["reshaped_input_sizes"])
                # The exact API format may vary slightly, we do a best-effort parse:
                masks = results[0].cpu().numpy()
                scores = outputs.iou_scores[0].cpu().numpy() if hasattr(outputs, "iou_scores") else np.ones(len(masks))
                
                # Squeeze dummy dimensions if they exist (e.g. [1, num_masks, H, W])
                if len(masks.shape) > 3:
                    masks = masks.squeeze(0)
                if len(scores.shape) > 1:
                    scores = scores.flatten()
                
                for i in range(len(scores)):
                    score = float(scores[i])
                    if score < score_threshold: continue
                    proposal = {"prompt": prompt, "score": score, "box": None, "segmentation": None, "backend": backend}
                    mask = masks[i]
                    if len(mask.shape) == 3 and mask.shape[0] == 1: mask = mask[0]
                    proposal["box"] = mask_to_bbox(mask)
                    proposal["segmentation"] = mask_to_polygon(mask)
                    
                    if proposal["box"] and proposal["box"][2] > 0 and proposal["box"][3] > 0:
                        all_proposals.append(proposal)
            except Exception as e:
                print(f"HF Transformers SAM 3 error on prompt '{prompt}': {e}")
                
    all_proposals.sort(key=lambda x: x["score"], reverse=True)
    return all_proposals[:max_detections]

def proposal_to_coco_annotation(proposal: Dict[str, Any], image_id: int, category_id: int) -> Dict[str, Any]:
    box = proposal["box"]
    area = box[2] * box[3]
    return {
        "id": int(uuid.uuid4().int >> 64) % 1000000000, 
        "image_id": image_id,
        "category_id": category_id,
        "bbox": box,
        "segmentation": proposal.get("segmentation", []),
        "area": area,
        "iscrowd": 0,
        "source": "sam3",
        "backend": proposal.get("backend", "unknown"),
        "status": "proposal",
        "prompt": proposal.get("prompt", ""),
        "score": proposal.get("score", 0.0)
    }

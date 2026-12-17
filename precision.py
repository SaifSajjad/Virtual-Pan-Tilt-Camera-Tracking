"""Step 1 display/measurement settings, never controller or reward settings."""
import math

PRECISION_OPTIONS = (15, 20, 30, 40)
DEFAULT_PRECISION = 20
CROSSHAIR_HALF_LENGTH_PX = 6


def validate_precision(value):
    if value not in PRECISION_OPTIONS:
        raise ValueError(f'Precision must be one of {PRECISION_OPTIONS} pixels')
    return int(value)


def precision_rate(infos, tolerance):
    """Same denominator/truth error as historical success, with a separate radius.

    Recompute from all episode steps when the display tolerance changes, so one
    percentage never mixes different thresholds. Missing detections count as
    failures. No existing info, reward, agent state or success field is edited.
    """
    tolerance = validate_precision(tolerance)
    if not infos:
        return None
    return sum(not info['lost'] and info['error_px'] <= tolerance for info in infos)/len(infos)


def detected_errors(detection, camera_size=(400, 300)):
    """Signed vision error: right/down positive; None when no target is detected.

    Preserve full floating-point values for calculations. The UI rounds only
    the text. Simulator truth is deliberately not substituted when detection is
    lost or biased by a partly visible contour.
    """
    if detection is None:
        return None
    dx = detection.center[0]-camera_size[0]/2
    dy = detection.center[1]-camera_size[1]/2
    return float(dx), float(dy), math.hypot(dx, dy)


def image_rect_to_view(bbox, view):
    """Scale rectangle EDGES, without inflating its contour-derived bounds."""
    x, y, width, height = bbox
    left, top, view_width, view_height = view
    sx, sy = view_width/400., view_height/300.
    x0, y0 = round(left+x*sx), round(top+y*sy)
    x1, y1 = round(left+(x+width)*sx), round(top+(y+height)*sy)
    return x0, y0, x1-x0, y1-y0

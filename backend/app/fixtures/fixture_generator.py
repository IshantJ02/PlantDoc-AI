"""PlantDoc AI — Evaluation Image Generator

Generates high-fidelity synthetic evaluation specimens for the 10 registered demo fixtures.
These images are stored in backend/app/fixtures/evaluation_images/ and serve as the
canonical reference specimens for perceptual hash indexing.
"""

from pathlib import Path
import cv2
import numpy as np


FIXTURE_DIR = Path(__file__).resolve().parent / "evaluation_images"


def generate_all_fixtures():
    FIXTURE_DIR.mkdir(parents=True, exist_ok=True)

    # 1. Tomato Early Blight
    img1 = np.zeros((450, 450, 3), dtype=np.uint8)
    img1[:] = (235, 235, 235)  # neutral light background
    # Foliage canopy
    cv2.ellipse(img1, (225, 225), (140, 95), 15, 0, 360, (35, 140, 48), -1)
    # Primary vein
    cv2.line(img1, (100, 200), (350, 250), (45, 165, 60), 3)
    # Concentric target-board lesions
    cv2.circle(img1, (200, 200), 32, (40, 180, 210), -1)  # Yellow halo
    cv2.circle(img1, (200, 200), 24, (20, 55, 95), -1)   # Dark brown ring
    cv2.circle(img1, (200, 200), 16, (30, 80, 130), -1)  # Inner brown ring
    cv2.circle(img1, (200, 200), 8, (15, 45, 80), -1)    # Core necrotic center
    # Secondary smaller lesion
    cv2.circle(img1, (280, 240), 18, (40, 180, 210), -1)
    cv2.circle(img1, (280, 240), 12, (20, 55, 95), -1)
    cv2.imwrite(str(FIXTURE_DIR / "tomato_early_blight.jpg"), img1)

    # 2. Tomato Healthy
    img2 = np.zeros((450, 450, 3), dtype=np.uint8)
    img2[:] = (235, 235, 235)
    cv2.ellipse(img2, (225, 225), (145, 100), 15, 0, 360, (38, 145, 52), -1)
    cv2.line(img2, (95, 195), (355, 255), (50, 175, 68), 3)
    # Side veins
    cv2.line(img2, (170, 210), (190, 145), (48, 168, 62), 2)
    cv2.line(img2, (230, 225), (250, 160), (48, 168, 62), 2)
    cv2.line(img2, (280, 238), (300, 185), (48, 168, 62), 2)
    cv2.imwrite(str(FIXTURE_DIR / "tomato_healthy.jpg"), img2)

    # 3. Potato Late Blight
    img3 = np.zeros((450, 450, 3), dtype=np.uint8)
    img3[:] = (230, 230, 230)
    cv2.ellipse(img3, (225, 225), (135, 95), -20, 0, 360, (35, 135, 45), -1)
    cv2.line(img3, (110, 270), (340, 180), (45, 160, 58), 3)
    # Large water-soaked irregular dark lesion expanding from margin
    pts_lesion = np.array([[240, 150], [330, 170], [310, 250], [250, 230], [210, 180]], np.int32)
    cv2.fillPoly(img3, [pts_lesion], (22, 50, 85))  # Dark brown/black
    cv2.polylines(img3, [pts_lesion], True, (45, 165, 195), 3)  # Pale/watery margin
    cv2.imwrite(str(FIXTURE_DIR / "potato_late_blight.jpg"), img3)

    # 4. Potato Healthy
    img4 = np.zeros((450, 450, 3), dtype=np.uint8)
    img4[:] = (230, 230, 230)
    cv2.ellipse(img4, (225, 225), (135, 95), -20, 0, 360, (40, 142, 50), -1)
    cv2.line(img4, (110, 270), (340, 180), (52, 170, 65), 3)
    cv2.imwrite(str(FIXTURE_DIR / "potato_healthy.jpg"), img4)

    # 5. Corn Common Rust
    img5 = np.zeros((500, 350, 3), dtype=np.uint8)
    img5[:] = (235, 235, 235)
    pts_corn = np.array([[120, 30], [230, 30], [210, 470], [140, 470]], np.int32)
    cv2.fillPoly(img5, [pts_corn], (32, 148, 45))
    cv2.line(img5, (175, 30), (175, 470), (48, 182, 62), 3)
    # Golden-cinnamon rust pustules
    pustule_coords = [
        (160, 120), (185, 150), (150, 210), (195, 240),
        (165, 300), (180, 340), (155, 390), (190, 420),
        (170, 170), (160, 260), (185, 280), (175, 220),
    ]
    for px, py in pustule_coords:
        cv2.ellipse(img5, (px, py), (7, 4), 0, 0, 360, (25, 85, 185), -1)  # Cinnamon/rust
        cv2.circle(img5, (px, py), 2, (15, 60, 150), -1)
    cv2.imwrite(str(FIXTURE_DIR / "corn_common_rust.jpg"), img5)

    # 6. Apple Black Rot
    img6 = np.zeros((450, 450, 3), dtype=np.uint8)
    img6[:] = (235, 235, 235)
    cv2.ellipse(img6, (225, 225), (130, 85), -25, 0, 360, (30, 138, 48), -1)
    cv2.line(img6, (100, 160), (330, 260), (45, 165, 62), 2)
    # Frogeye circular spots with purple borders
    for ax, ay, r in [(180, 200, 20), (260, 230, 16), (220, 260, 14)]:
        cv2.circle(img6, (ax, ay), r, (70, 30, 85), -1)   # Purple-dark border
        cv2.circle(img6, (ax, ay), r - 5, (30, 75, 125), -1)  # Tan center
        cv2.circle(img6, (ax, ay), 2, (10, 20, 30), -1)       # Central black pycnidia
    cv2.imwrite(str(FIXTURE_DIR / "apple_black_rot.jpg"), img6)

    # 7. Grape Black Rot
    img7 = np.zeros((450, 450, 3), dtype=np.uint8)
    img7[:] = (230, 230, 230)
    cv2.circle(img7, (225, 225), 110, (35, 140, 45), -1)
    cv2.circle(img7, (160, 170), 60, (35, 140, 45), -1)
    cv2.circle(img7, (290, 170), 60, (35, 140, 45), -1)
    cv2.line(img7, (225, 330), (225, 130), (50, 170, 65), 2)
    # Reddish brown spots
    for gx, gy in [(190, 190), (240, 210), (210, 250), (260, 180)]:
        cv2.circle(img7, (gx, gy), 14, (20, 35, 80), -1)
        cv2.circle(img7, (gx, gy), 9, (25, 55, 120), -1)
    cv2.imwrite(str(FIXTURE_DIR / "grape_black_rot.jpg"), img7)

    # 8. Rice Brown Spot
    img8 = np.zeros((500, 300, 3), dtype=np.uint8)
    img8[:] = (235, 235, 235)
    pts_rice = np.array([[120, 20], [180, 20], [190, 480], [110, 480]], np.int32)
    cv2.fillPoly(img8, [pts_rice], (35, 145, 50))
    cv2.line(img8, (150, 20), (150, 480), (50, 175, 70), 2)
    # Oval brown spots with yellow halos
    for rx, ry in [(150, 100), (145, 180), (155, 250), (148, 330), (152, 410)]:
        cv2.ellipse(img8, (rx, ry), (12, 6), 90, 0, 360, (40, 190, 210), -1)
        cv2.ellipse(img8, (rx, ry), (7, 3), 90, 0, 360, (20, 50, 95), -1)
    cv2.imwrite(str(FIXTURE_DIR / "rice_brown_spot.jpg"), img8)

    # 9. Tomato Late Blight
    img9 = np.zeros((450, 450, 3), dtype=np.uint8)
    img9[:] = (235, 235, 235)
    cv2.ellipse(img9, (225, 225), (140, 95), 15, 0, 360, (35, 138, 48), -1)
    cv2.line(img9, (100, 200), (350, 250), (45, 165, 60), 3)
    # Irregular greasy water-soaked lesions spreading across leaf
    pts_tlb = np.array([[160, 170], [250, 160], [280, 220], [220, 260], [150, 220]], np.int32)
    cv2.fillPoly(img9, [pts_tlb], (25, 48, 75))
    cv2.polylines(img9, [pts_tlb], True, (45, 160, 180), 2)
    cv2.imwrite(str(FIXTURE_DIR / "tomato_late_blight.jpg"), img9)

    # 10. Modern Car on Road (Deliberate Negative Test Specimen)
    car_img = np.zeros((400, 600, 3), dtype=np.uint8)
    car_img[0:160, :] = (210, 160, 90)  # Sky
    car_img[120:180, :] = (40, 125, 45)  # Distant verge greenery
    for cx in range(30, 600, 45):
        cv2.circle(car_img, (cx, 130), 25, (30, 115, 40), -1)
    car_img[180:400, :] = (80, 80, 80)  # Asphalt road
    cv2.line(car_img, (300, 220), (300, 390), (220, 220, 220), 4)  # Lane marker
    cv2.rectangle(car_img, (180, 200), (450, 310), (160, 150, 140), -1)  # Car body
    cv2.rectangle(car_img, (240, 160), (390, 200), (140, 130, 120), -1)  # Cabin
    cv2.circle(car_img, (230, 310), 30, (30, 30, 30), -1)  # Wheels
    cv2.circle(car_img, (400, 310), 30, (30, 30, 30), -1)
    cv2.rectangle(car_img, (250, 165), (380, 195), (60, 60, 60), -1)  # Windshield
    cv2.imwrite(str(FIXTURE_DIR / "modern_car_on_road.jpg"), car_img)

    print(f"Generated 10 canonical evaluation images in: {FIXTURE_DIR}")


if __name__ == "__main__":
    generate_all_fixtures()

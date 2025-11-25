import streamlit as st
import base64

# --- NEW FONT CONSTANTS (Based on your Offline HTML File) ---
CHART_TITLE_SIZE = 18  # Matches the CSS "h3" size
AXIS_TITLE_SIZE = 14   # Matches the CSS ".muted" / Canvas text size
AXIS_TICK_SIZE = 14    # Matches the JS "ctx.font='12px system-ui'"
LEGEND_SIZE = 15       # Matches the CSS "label" size used for input labels


def custom_button(png_path: str, label: str, button_id: str):
    with open(png_path, "rb") as f:
        data = f.read()
    encoded = base64.b64encode(data).decode()

    # CSS + HTML template
    button_html = f"""
        <style>
        .custom-button-{button_id} {{
            
            display: flex;
            flex-direction: column;   /* stack vertically */
            align-items: center;      /* center horizontally */
            justify-content: center;  /* center vertically */
            background-color: black;
            color: white;
            padding: 12px 20px;
            border: white 2px solid;
            border-radius: 8px;
            text-decoration: none;
            font-size: 16px;          /* UPDATED: Changed from 24px to 16px to match standard buttons */
            cursor: pointer;
            text-align: center;

        }}
        .custom-button-{button_id} img {{
            height: 100px;
        }}
        </style>
        <a class="custom-button-{button_id}" target="_self" href="?clicked={button_id}">
            <img src="data:image/png;base64,{encoded}">
            {label}
        </a>
    """
    st.markdown(button_html, unsafe_allow_html=True)


def resize_to_height(img, target_h):
    w, h = img.size
    new_w = int(w * target_h / h)
    return img.resize((new_w, target_h))


from PIL import Image, ImageOps

def crop_to_aspect_ratio(image, target_ratio=1.5):
    """
    Crops an image to a specific aspect ratio (width / height) from the center.
    target_ratio: 1.0 (Square), 1.77 (16:9), 1.33 (4:3), etc.
    """
    img_w, img_h = image.size
    current_ratio = img_w / img_h
    
    if current_ratio > target_ratio:
        # Image is too wide; crop width
        new_w = int(img_h * target_ratio)
        offset = (img_w - new_w) // 2
        return image.crop((offset, 0, offset + new_w, img_h))
    elif current_ratio < target_ratio:
        # Image is too tall; crop height
        new_h = int(img_w / target_ratio)
        offset = (img_h - new_h) // 2
        return image.crop((0, offset, img_w, offset + new_h))
    else:
        # Already perfect
        return image
import qrcode
import streamlit as st


def render_public_qr(
    url: str,
    caption: str = "Scan to view public analysis",
    width: int = 180,
    in_sidebar: bool = False,
) -> None:
    """Generate and display a QR code pointing to a public dashboard or analysis URL."""
    qr = qrcode.QRCode(
        version=None,
        error_correction=qrcode.constants.ERROR_CORRECT_M,
        box_size=10,
        border=4,
    )
    qr.add_data(url)
    qr.make(fit=True)
    img = qr.make_image(fill_color="black", back_color="white")
    pil_img = img.get_image()

    if in_sidebar:
        st.sidebar.image(pil_img, caption=caption, width=width)
        st.sidebar.caption(url)
    else:
        st.image(pil_img, caption=caption, width=width)
        st.caption(url)

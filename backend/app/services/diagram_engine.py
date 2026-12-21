"""
Infera 2.0 — Subject-Matter Textbook Diagram & Lecturer Avatar Engine
Draws authentic, academic-grade engineering schematics and picture-in-picture
educator avatars for 1080p educational lecture videos.
"""

import math
from typing import Optional, Tuple
from PIL import Image, ImageDraw, ImageFont

# Color Palettes
CYAN = (0, 229, 255)
DARK_BG = (10, 16, 28)
CARD_BG = (17, 24, 39)
BORDER_COL = (30, 41, 59)
TEXT_WHITE = (248, 250, 252)
TEXT_MUTED = (148, 163, 184)
GOLD = (245, 158, 11)
GREEN = (16, 185, 129)
ROSE = (244, 63, 94)
PURPLE = (168, 85, 247)
BLUE = (59, 130, 246)

def _get_font(size: int = 16, bold: bool = False):
    # Try standard Windows TrueType fonts, fallback to default
    font_names = ["segoeui.ttf", "arial.ttf", "tahoma.ttf", "calibri.ttf"]
    if bold:
        font_names = ["segoeuib.ttf", "arialbd.ttf", "tahomabd.ttf", "calibrib.ttf"]
    for fn in font_names:
        try:
            return ImageFont.truetype(fn, size)
        except Exception:
            continue
    return ImageFont.load_default()

def draw_lecturer_pip(draw: ImageDraw.ImageDraw, x: int, y: int, w: int, h: int, name: str = "Prof. Arthur Vance", role: str = "Senior University Lecturer"):
    """
    Draws a Picture-in-Picture (PiP) educational presenter avatar in the corner.
    """
    # Outer Card Frame
    draw.rounded_rectangle([x, y, x + w, y + h], radius=16, fill=(11, 19, 41, 240), outline=CYAN, width=2)
    
    # Top Live Speaking Pill
    pill_w = 110
    pill_h = 22
    pill_x = x + 16
    pill_y = y + 14
    draw.rounded_rectangle([pill_x, pill_y, pill_x + pill_w, pill_y + pill_h], radius=11, fill=(244, 63, 94, 50), outline=ROSE, width=1)
    draw.ellipse([pill_x + 8, pill_y + 7, pill_x + 16, pill_y + 15], fill=ROSE)
    font_xs = _get_font(11, bold=True)
    draw.text((pill_x + 22, pill_y + 4), "EXPLAINING", font=font_xs, fill=(255, 220, 220))

    # Circular Avatar Frame
    center_x = x + w // 2
    avatar_radius = 56
    avatar_y = y + 95
    
    # Glow / Ring
    draw.ellipse([center_x - avatar_radius - 4, avatar_y - avatar_radius - 4, center_x + avatar_radius + 4, avatar_y + avatar_radius + 4], outline=CYAN, width=2)
    draw.ellipse([center_x - avatar_radius, avatar_y - avatar_radius, center_x + avatar_radius, avatar_y + avatar_radius], fill=(24, 34, 60))

    # Academic Lecturer Illustration (Head, Glasses, Suit & Tie)
    # Head
    draw.ellipse([center_x - 22, avatar_y - 36, center_x + 22, avatar_y + 8], fill=(254, 215, 170))
    # Hair
    draw.chord([center_x - 24, avatar_y - 44, center_x + 24, avatar_y - 14], start=180, end=360, fill=(71, 85, 105))
    # Glasses
    draw.rectangle([center_x - 18, avatar_y - 20, center_x - 4, avatar_y - 12], outline=(30, 41, 59), width=2)
    draw.rectangle([center_x + 4, avatar_y - 20, center_x + 18, avatar_y - 12], outline=(30, 41, 59), width=2)
    draw.line([center_x - 4, avatar_y - 16, center_x + 4, avatar_y - 16], fill=(30, 41, 59), width=2)
    # Smile
    draw.arc([center_x - 8, avatar_y - 6, center_x + 8, avatar_y + 4], start=20, end=160, fill=(180, 83, 9), width=2)
    # Suit / Shoulders
    draw.chord([center_x - 48, avatar_y + 8, center_x + 48, avatar_y + 88], start=180, end=360, fill=(30, 41, 59))
    # Shirt Collar & Red Tie
    draw.polygon([(center_x - 12, avatar_y + 8), (center_x + 12, avatar_y + 8), (center_x, avatar_y + 24)], fill=(255, 255, 255))
    draw.polygon([(center_x - 4, avatar_y + 20), (center_x + 4, avatar_y + 20), (center_x + 6, avatar_y + 50), (center_x, avatar_y + 56), (center_x - 6, avatar_y + 50)], fill=ROSE)

    # Name & Title
    font_name = _get_font(15, bold=True)
    font_role = _get_font(11, bold=False)
    
    name_w = len(name) * 7.5
    draw.text((center_x - name_w // 2, y + 172), name, font=font_name, fill=TEXT_WHITE)
    role_w = len(role) * 5.5
    draw.text((center_x - role_w // 2, y + 196), role, font=font_role, fill=CYAN)

def draw_osi_model(draw: ImageDraw.ImageDraw, x: int, y: int, w: int, h: int):
    """
    Renders an authentic, 7-tiered textbook OSI reference stack with protocol examples and PDUs.
    """
    layers = [
        ("7. APPLICATION", "HTTP, DNS, SMTP, FTP", "Data", (225, 29, 72)),
        ("6. PRESENTATION", "SSL, TLS, JPEG, ASCII", "Data", (217, 119, 6)),
        ("5. SESSION", "Sockets, RPC, NetBIOS", "Data", (5, 150, 105)),
        ("4. TRANSPORT", "TCP (Reliable), UDP (Fast)", "Segments", (2, 132, 199)),
        ("3. NETWORK", "IPv4, IPv6, ICMP, Routers", "Packets", (99, 102, 241)),
        ("2. DATA LINK", "MAC, HDLC, PPP, Switches", "Frames", (139, 92, 246)),
        ("1. PHYSICAL", "Bits, Signals, Cables, Hubs", "Raw Bits", (71, 85, 105))
    ]
    
    font_title = _get_font(16, bold=True)
    font_lbl = _get_font(13, bold=True)
    font_sub = _get_font(11, bold=False)
    font_pdu = _get_font(11, bold=True)

    # Title header
    draw.text((x + 10, y), "OSI 7-LAYER REFERENCE MODEL", font=font_title, fill=CYAN)
    
    layer_h = 38
    spacing = 8
    start_y = y + 36

    # Encapsulation flow indicator
    draw.text((x + 10, start_y - 20), "Layer & Name", font=font_sub, fill=TEXT_MUTED)
    draw.text((x + 220, start_y - 20), "Core Protocols & Functions", font=font_sub, fill=TEXT_MUTED)
    draw.text((x + w - 75, start_y - 20), "PDU Unit", font=font_sub, fill=TEXT_MUTED)

    for i, (lname, protox, pdu, col) in enumerate(layers):
        cur_y = start_y + i * (layer_h + spacing)
        # Background block
        draw.rounded_rectangle([x, cur_y, x + w, cur_y + layer_h], radius=8, fill=(20, 28, 48), outline=col, width=2)
        # Colored left accent
        draw.rounded_rectangle([x, cur_y, x + 8, cur_y + layer_h], radius=4, fill=col)
        # Layer name
        draw.text((x + 18, cur_y + 10), lname, font=font_lbl, fill=TEXT_WHITE)
        # Protocols
        draw.text((x + 200, cur_y + 11), protox, font=font_sub, fill=(203, 213, 225))
        # PDU Badge
        pdu_w = 70
        draw.rounded_rectangle([x + w - pdu_w - 10, cur_y + 8, x + w - 10, cur_y + layer_h - 8], radius=6, fill=col)
        draw.text((x + w - pdu_w + 2, cur_y + 11), pdu, font=font_pdu, fill=(255, 255, 255))

    # Bottom encapsulation note
    enc_y = start_y + 7 * (layer_h + spacing) + 4
    draw.text((x + 10, enc_y), "Data Encapsulation Flow: Data ➔ Segments ➔ Packets ➔ Frames ➔ Bits", font=font_sub, fill=GOLD)

def draw_hdlc_frame(draw: ImageDraw.ImageDraw, x: int, y: int, w: int, h: int):
    """
    Renders HDLC Synchronous Frame Architecture with field bit allocations.
    """
    font_title = _get_font(16, bold=True)
    font_lbl = _get_font(12, bold=True)
    font_sub = _get_font(11, bold=False)

    draw.text((x + 10, y), "HDLC SYNCHRONOUS FRAME ARCHITECTURE", font=font_title, fill=CYAN)

    fields = [
        ("FLAG", "01111110", "8 bits", (225, 29, 72)),
        ("ADDRESS", "Secondary ID", "8/16 bits", (59, 130, 246)),
        ("CONTROL", "I / S / U Frame", "8/16 bits", (168, 85, 247)),
        ("INFORMATION (PAYLOAD)", "User Data from Network Layer", "Variable", (16, 185, 129)),
        ("FCS (CRC)", "16/32-bit CRC", "16/32 bits", (245, 158, 11)),
        ("FLAG", "01111110", "8 bits", (225, 29, 72))
    ]

    # Frame box
    start_y = y + 55
    total_w = w - 20
    # Field width proportions
    proportions = [0.13, 0.15, 0.15, 0.30, 0.14, 0.13]
    cur_x = x + 10

    for i, (name, desc, bits, col) in enumerate(fields):
        fw = int(total_w * proportions[i])
        draw.rounded_rectangle([cur_x, start_y, cur_x + fw - 4, start_y + 75], radius=8, fill=(24, 34, 56), outline=col, width=2)
        # Top title
        draw.text((cur_x + 6, start_y + 8), name[:14], font=font_lbl, fill=TEXT_WHITE)
        # Description
        draw.text((cur_x + 6, start_y + 32), desc[:15], font=font_sub, fill=CYAN)
        # Bits pill
        draw.text((cur_x + 6, start_y + 54), bits, font=font_sub, fill=col)
        cur_x += fw

    # Key Engineering Rules Callout Card
    card_y = start_y + 100
    draw.rounded_rectangle([x + 10, card_y, x + w - 10, card_y + 150], radius=12, fill=(15, 23, 42), outline=BORDER_COL, width=1)
    draw.text((x + 24, card_y + 14), "Critical HDLC Operational Mechanics:", font=_get_font(14, bold=True), fill=GOLD)
    
    rules = [
        "1. Bit Stuffing: Transmitter injects '0' after five consecutive '1's to prevent flag imitation.",
        "2. FCS Field: Cyclic Redundancy Check (CRC-16 or CRC-32) detects burst bit errors.",
        "3. Frame Types: Information (User Data), Supervisory (ACK/NACK flow), Unnumbered (Control).",
        "4. Synchronous Operation: Continuous clocking guarantees boundary alignment."
    ]
    for rIdx, r in enumerate(rules):
        draw.text((x + 24, card_y + 44 + rIdx * 25), r, font=font_sub, fill=(226, 232, 240))

def draw_aloha_timeline(draw: ImageDraw.ImageDraw, x: int, y: int, w: int, h: int):
    """
    Renders Pure ALOHA vs Slotted ALOHA collision timeline & vulnerable period.
    """
    font_title = _get_font(16, bold=True)
    font_lbl = _get_font(13, bold=True)
    font_sub = _get_font(11, bold=False)

    draw.text((x + 10, y), "ALOHA PROTOCOL COLLISION TIMELINE", font=font_title, fill=CYAN)

    # 1. Pure ALOHA Section
    pure_y = y + 45
    draw.text((x + 10, pure_y), "Pure ALOHA: Vulnerable Period = 2 * Tfr | Max Throughput = 18.4% (G = 0.5)", font=font_lbl, fill=ROSE)
    # Timeline bar
    draw.line([x + 10, pure_y + 35, x + w - 10, pure_y + 35], fill=TEXT_MUTED, width=2)
    # Collision Frame A and Frame B
    draw.rounded_rectangle([x + 60, pure_y + 20, x + 160, pure_y + 50], radius=6, fill=(244, 63, 94, 80), outline=ROSE, width=2)
    draw.text((x + 85, pure_y + 26), "Frame 1", font=font_sub, fill=TEXT_WHITE)
    draw.rounded_rectangle([x + 120, pure_y + 10, x + 220, pure_y + 40], radius=6, fill=(245, 158, 11, 80), outline=GOLD, width=2)
    draw.text((x + 145, pure_y + 16), "Frame 2", font=font_sub, fill=TEXT_WHITE)
    # Collision Callout
    draw.text((x + 240, pure_y + 22), "⚡ COLLISION (Overlap in 2*Tfr)", font=_get_font(11, bold=True), fill=ROSE)

    # 2. Slotted ALOHA Section
    slot_y = pure_y + 90
    draw.text((x + 10, slot_y), "Slotted ALOHA: Vulnerable Period = 1 * Tfr | Max Throughput = 36.8% (G = 1.0)", font=font_lbl, fill=GREEN)
    draw.line([x + 10, slot_y + 35, x + w - 10, slot_y + 35], fill=TEXT_MUTED, width=2)
    
    # Discrete Slots
    for sIdx in range(4):
        sx = x + 40 + sIdx * 100
        draw.line([sx, slot_y + 15, sx, slot_y + 55], fill=(71, 85, 105), width=1)
        draw.text((sx + 35, slot_y + 60), f"Slot {sIdx+1}", font=font_sub, fill=TEXT_MUTED)

    # Successful Frame in Slot 1
    draw.rounded_rectangle([x + 45, slot_y + 20, x + 135, slot_y + 50], radius=6, fill=(16, 185, 129, 60), outline=GREEN, width=2)
    draw.text((x + 65, slot_y + 26), "Success", font=font_sub, fill=TEXT_WHITE)

    # Comparison Table
    tbl_y = slot_y + 95
    draw.rounded_rectangle([x + 10, tbl_y, x + w - 10, tbl_y + 105], radius=10, fill=(17, 24, 39), outline=BORDER_COL, width=1)
    draw.text((x + 24, tbl_y + 12), "Throughput Equation", font=_get_font(12, bold=True), fill=CYAN)
    draw.text((x + 220, tbl_y + 12), "Vulnerable Window", font=_get_font(12, bold=True), fill=CYAN)
    draw.text((x + 390, tbl_y + 12), "Peak Efficiency", font=_get_font(12, bold=True), fill=CYAN)
    
    draw.text((x + 24, tbl_y + 40), "S = G * e^(-2G)", font=_get_font(13, bold=True), fill=TEXT_WHITE)
    draw.text((x + 220, tbl_y + 40), "2 * Tfr (Continuous)", font=font_sub, fill=(203, 213, 225))
    draw.text((x + 390, tbl_y + 40), "18.4% (at G = 0.5)", font=_get_font(13, bold=True), fill=ROSE)

    draw.text((x + 24, tbl_y + 70), "S = G * e^(-G)", font=_get_font(13, bold=True), fill=TEXT_WHITE)
    draw.text((x + 220, tbl_y + 70), "1 * Tfr (Synchronized)", font=font_sub, fill=(203, 213, 225))
    draw.text((x + 390, tbl_y + 70), "36.8% (at G = 1.0)", font=_get_font(13, bold=True), fill=GREEN)

def draw_generic_concept_diagram(draw: ImageDraw.ImageDraw, x: int, y: int, w: int, h: int, title: str, points: list):
    """
    Renders an engineering modular pipeline card with data flow arrows.
    """
    font_title = _get_font(16, bold=True)
    font_lbl = _get_font(13, bold=True)
    font_sub = _get_font(11, bold=False)

    draw.text((x + 10, y), f"MECHANISM: {title.upper()[:35]}", font=font_title, fill=CYAN)

    # 3 Stage Pipeline
    stages = [
        ("1. Input Data & Headers", "Packet framing & bit synchronization", BLUE),
        ("2. Protocol Engine", "State validation & error verification", PURPLE),
        ("3. Verified Delivery", "Deterministic forwarding / ACK reply", GREEN)
    ]

    card_w = w - 20
    stage_h = 70
    start_y = y + 45

    for sIdx, (stitle, sdesc, col) in enumerate(stages):
        cy = start_y + sIdx * (stage_h + 30)
        draw.rounded_rectangle([x + 10, cy, x + 10 + card_w, cy + stage_h], radius=10, fill=(20, 28, 48), outline=col, width=2)
        draw.text((x + 30, cy + 14), stitle, font=font_lbl, fill=TEXT_WHITE)
        draw.text((x + 30, cy + 40), sdesc, font=font_sub, fill=(203, 213, 225))
        
        # Connecting Arrow
        if sIdx < len(stages) - 1:
            arrow_y = cy + stage_h + 14
            draw.text((x + card_w // 2, arrow_y - 6), "▼", font=_get_font(14, bold=True), fill=CYAN)

def match_and_render_diagram(concept_title: str, content_text: str, draw: ImageDraw.ImageDraw, x: int, y: int, w: int, h: int):
    """
    Inspects concept title and excerpts to select and draw the authentic textbook diagram.
    """
    combined = f"{concept_title} {content_text}".lower()

    if any(k in combined for k in ["osi", "7-layer", "seven layer", "reference model", "encapsulation", "physical layer", "network layer"]):
        draw_osi_model(draw, x, y, w, h)
    elif any(k in combined for k in ["hdlc", "frame format", "framing", "bit stuffing", "fcs", "flag 01111110"]):
        draw_hdlc_frame(draw, x, y, w, h)
    elif any(k in combined for k in ["aloha", "pure aloha", "slotted aloha", "vulnerable period", "collision", "throughput s ="]):
        draw_aloha_timeline(draw, x, y, w, h)
    else:
        # Generic structured engineering architecture
        draw_generic_concept_diagram(draw, x, y, w, h, concept_title, ["Header Validation", "Checksum Control", "Flow Delivery"])

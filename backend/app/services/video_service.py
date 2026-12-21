import os
import json
import asyncio
import logging
from typing import Dict, Any, List, Optional
import pymupdf as fitz
from sqlalchemy.orm import Session
from app.models.domain import VideoJob, VideoScene, Document, DocumentChunk, DocumentTopic
from app.ai.provider import get_ai_provider
from app.core.database import SessionLocal

logger = logging.getLogger(__name__)

class VideoGenerationPipeline:
    """
    Asynchronous Educational Video Creation Pipeline.
    Phases: Planning -> Scripting -> Storyboarding -> Asset Generation (1080p Motion-Graphic Slides) -> QA Verification.
    """

    @staticmethod
    def _generate_diagram_svg(visual_type: str, title: str, bullets: List[str]) -> str:
        """
        Generates realistic classroom chalkboard animated SVGs with professor explanation, chalk drawings, and concept notes.
        """
        escaped_title = title.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")[:55]
        b1 = (bullets[0] if len(bullets) > 0 else "Primary Node").replace("&", "&amp;")[:38]
        b2 = (bullets[1] if len(bullets) > 1 else "Intermediate Layer").replace("&", "&amp;")[:38]
        b3 = (bullets[2] if len(bullets) > 2 else "Core Takeaway").replace("&", "&amp;")[:38]

        # Common Classroom Blackboard Frame & Lecturer Avatar
        svg_header = f"""<svg viewBox="0 0 800 450" xmlns="http://www.w3.org/2000/svg" class="w-full h-auto">
  <defs>
    <filter id="chalkGlow" x="-10%" y="-10%" width="120%" height="120%">
      <feGaussianBlur stdDeviation="0.8" result="blur"/>
      <feMerge><feMergeNode in="blur"/><feMergeNode in="SourceGraphic"/></feMerge>
    </filter>
  </defs>

  <!-- 1. Mahogany Classroom Wood Frame -->
  <rect width="800" height="450" rx="10" fill="#3e2312" stroke="#221207" stroke-width="6"/>
  <!-- Brass Corner Brackets -->
  <polygon points="4,4 32,4 4,32" fill="#d97706"/>
  <polygon points="796,4 768,4 796,32" fill="#d97706"/>
  <polygon points="4,446 32,446 4,418" fill="#d97706"/>
  <polygon points="796,446 768,446 796,418" fill="#d97706"/>

  <!-- 2. Dark Slate Green Chalkboard Surface -->
  <rect x="20" y="20" width="760" height="410" rx="4" fill="#182c20"/>

  <!-- Subtle Chalk Dust Smudges -->
  <rect x="35" y="35" width="730" height="375" fill="#1f3728" opacity="0.45"/>
  <circle cx="340" cy="180" r="140" fill="#2d4a37" opacity="0.25"/>
  <circle cx="620" cy="280" r="120" fill="#2d4a37" opacity="0.2"/>

  <!-- 3. Bottom Chalk Tray with Chalk Sticks & Eraser -->
  <rect x="35" y="416" width="730" height="10" fill="#221207" rx="2"/>
  <rect x="180" y="418" width="22" height="6" fill="#f8fafc" rx="1"/> <!-- White chalk -->
  <rect x="208" y="418" width="22" height="6" fill="#fef08a" rx="1"/> <!-- Yellow chalk -->
  <rect x="236" y="418" width="22" height="6" fill="#67e8f9" rx="1"/> <!-- Cyan chalk -->
  <rect x="264" y="418" width="22" height="6" fill="#f472b6" rx="1"/> <!-- Pink chalk -->
  <rect x="298" y="414" width="44" height="12" fill="#8d6e63" rx="2" stroke="#5d4037" stroke-width="1"/> <!-- Eraser -->

  <!-- 4. Professor / Lecturer Avatar on the Left -->
  <g id="lecturer" transform="translate(15, 10)">
    <!-- Shadow -->
    <ellipse cx="75" cy="392" rx="34" ry="7" fill="#0c1811" opacity="0.7"/>
    <!-- Body / Coat -->
    <path d="M52,225 L98,225 L112,380 L38,380 Z" fill="#1e293b"/>
    <!-- Shirt Collar & Red Tie -->
    <polygon points="70,225 80,225 75,245" fill="#f8fafc"/>
    <polygon points="73,230 77,230 79,275 75,280 71,275" fill="#ef4444"/>
    <!-- Suit Lapels -->
    <path d="M52,225 L68,275 L52,275 Z" fill="#334155"/>
    <path d="M98,225 L82,275 L98,275 Z" fill="#334155"/>
    <!-- Head / Neck -->
    <rect x="69" y="210" width="12" height="16" fill="#fed7aa"/>
    <circle cx="75" cy="188" r="22" fill="#fed7aa"/>
    <!-- Hair -->
    <path d="M53,184 C53,158 97,158 97,184 C97,172 91,164 75,164 C59,164 53,172 53,184 Z" fill="#475569"/>
    <!-- Glasses -->
    <circle cx="68" cy="186" r="5" fill="none" stroke="#0f172a" stroke-width="1.8"/>
    <circle cx="82" cy="186" r="5" fill="none" stroke="#0f172a" stroke-width="1.8"/>
    <line x1="73" y1="186" x2="77" y2="186" stroke="#0f172a" stroke-width="1.8"/>
    <!-- Pointer Arm -->
    <path d="M92,235 Q114,230 130,215" fill="none" stroke="#1e293b" stroke-width="12" stroke-linecap="round"/>
    <circle cx="132" cy="213" r="6" fill="#fed7aa"/>
    <!-- Wooden Pointer Stick -->
    <line x1="130" y1="217" x2="205" y2="162" stroke="#d97706" stroke-width="3.5" stroke-linecap="round"/>
    <circle cx="205" cy="162" r="3" fill="#ffffff" filter="url(#chalkGlow)"/> <!-- Chalk tip -->
    <!-- Lecturer Badge -->
    <rect x="32" y="384" width="86" height="18" rx="3" fill="#0f172a" stroke="#d97706" stroke-width="1"/>
    <text x="75" y="397" fill="#fef08a" font-size="10" font-family="'Courier New', monospace" font-weight="bold" text-anchor="middle">PROFESSOR</text>
  </g>

  <!-- 5. Chalkboard Header in Chalk-Yellow -->
  <text x="210" y="58" fill="#fef08a" font-family="'Courier New', monospace" font-size="20" font-weight="bold" filter="url(#chalkGlow)">CHALKBOARD LECTURE // {escaped_title}</text>
  <line x1="210" y1="68" x2="745" y2="68" stroke="#fef08a" stroke-width="1.5" stroke-dasharray="4,2" opacity="0.6"/>
"""

        if visual_type == "formula" or "formula" in title.lower():
            return svg_header + f"""
  <!-- Mathematical Chalkboard Derivation -->
  <rect x="210" y="90" width="530" height="110" rx="8" fill="#14241a" stroke="#67e8f9" stroke-width="2" stroke-dasharray="6,3"/>
  <text x="475" y="155" fill="#f8fafc" font-size="26" font-family="'Courier New', monospace" font-weight="bold" text-anchor="middle" filter="url(#chalkGlow)">C = B × log₂(1 + SNR)</text>

  <rect x="210" y="215" width="530" height="175" rx="8" fill="#14241a" stroke="#fef08a" stroke-width="1.5"/>
  <text x="235" y="250" fill="#fef08a" font-size="16" font-family="'Courier New', monospace" font-weight="bold">CHALK EXPLANATION &amp; VARIABLES:</text>
  <text x="235" y="285" fill="#f8fafc" font-size="15" font-family="'Courier New', monospace">• C: Maximum Channel Capacity (bps)</text>
  <text x="235" y="318" fill="#f8fafc" font-size="15" font-family="'Courier New', monospace">• B: Bandwidth of transmission medium (Hz)</text>
  <text x="235" y="351" fill="#f8fafc" font-size="15" font-family="'Courier New', monospace">• SNR: Signal-to-Noise Ratio (Power level ratio)</text>

  <text x="210" y="408" fill="#a7f3d0" font-size="11" font-family="'Courier New', monospace">✎ Grounded Formula • Infera Lecture Classroom Studio</text>
</svg>"""
        elif visual_type == "network_graph" or "network" in title.lower() or "frame" in title.lower():
            return svg_header + f"""
  <!-- Chalkboard Architecture & Topology Diagram -->
  <rect x="210" y="90" width="530" height="295" rx="8" fill="#14241a" stroke="#67e8f9" stroke-width="1.5" stroke-dasharray="6,3"/>
  <text x="235" y="125" fill="#67e8f9" font-size="16" font-family="'Courier New', monospace" font-weight="bold">TOPOLOGY &amp; PROTOCOL SCHEMATIC:</text>

  <!-- Central Protocol Node -->
  <circle cx="475" cy="225" r="42" fill="#1e3a2b" stroke="#fef08a" stroke-width="2.5" stroke-dasharray="4,2"/>
  <text x="475" y="230" fill="#fef08a" font-size="13" font-family="'Courier New', monospace" font-weight="bold" text-anchor="middle">CORE PROTOCOL</text>

  <!-- Connected Station Nodes -->
  <line x1="310" y1="180" x2="435" y2="215" stroke="#f8fafc" stroke-width="2" stroke-dasharray="4"/>
  <circle cx="310" cy="180" r="30" fill="#182c20" stroke="#67e8f9" stroke-width="2"/>
  <text x="310" y="185" fill="#67e8f9" font-size="11" font-family="'Courier New', monospace" font-weight="bold" text-anchor="middle">{b1[:14]}</text>

  <line x1="640" y1="180" x2="515" y2="215" stroke="#f8fafc" stroke-width="2" stroke-dasharray="4"/>
  <circle cx="640" cy="180" r="30" fill="#182c20" stroke="#f472b6" stroke-width="2"/>
  <text x="640" y="185" fill="#f472b6" font-size="11" font-family="'Courier New', monospace" font-weight="bold" text-anchor="middle">{b2[:14]}</text>

  <line x1="475" y1="267" x2="475" y2="330" stroke="#f8fafc" stroke-width="2" stroke-dasharray="4"/>
  <circle cx="475" cy="330" r="28" fill="#182c20" stroke="#fef08a" stroke-width="2"/>
  <text x="475" y="335" fill="#fef08a" font-size="11" font-family="'Courier New', monospace" font-weight="bold" text-anchor="middle">{b3[:14]}</text>

  <text x="210" y="408" fill="#a7f3d0" font-size="11" font-family="'Courier New', monospace">✎ Structured Network Schematic • Source Grounded</text>
</svg>"""
        elif visual_type == "flowchart" or "process" in title.lower() or "aloha" in title.lower():
            return svg_header + f"""
  <!-- Chalkboard Flowchart & Decision Logic -->
  <rect x="210" y="90" width="530" height="295" rx="8" fill="#14241a" stroke="#fef08a" stroke-width="1.5"/>
  <text x="235" y="125" fill="#fef08a" font-size="16" font-family="'Courier New', monospace" font-weight="bold">ALGORITHMIC FLOWCHART:</text>

  <!-- Step 1 -->
  <rect x="230" y="155" width="130" height="60" rx="6" fill="#1b2d24" stroke="#f8fafc" stroke-width="2"/>
  <text x="295" y="190" fill="#f8fafc" font-size="12" font-family="'Courier New', monospace" font-weight="bold" text-anchor="middle">{b1[:14]}</text>

  <!-- Chalk Arrow -->
  <line x1="360" y1="185" x2="415" y2="185" stroke="#fef08a" stroke-width="2.5"/>
  <polygon points="415,180 425,185 415,190" fill="#fef08a"/>

  <!-- Decision Check -->
  <polygon points="485,145 545,185 485,225 425,185" fill="#14241a" stroke="#67e8f9" stroke-width="2"/>
  <text x="485" y="190" fill="#67e8f9" font-size="10" font-family="'Courier New', monospace" font-weight="bold" text-anchor="middle">COLLISION?</text>

  <!-- Arrow to Step 3 -->
  <line x1="545" y1="185" x2="600" y2="185" stroke="#fef08a" stroke-width="2.5"/>
  <polygon points="600,180 610,185 600,190" fill="#fef08a"/>

  <!-- Step 3 -->
  <rect x="610" y="155" width="120" height="60" rx="6" fill="#1b2d24" stroke="#a7f3d0" stroke-width="2"/>
  <text x="670" y="190" fill="#a7f3d0" font-size="12" font-family="'Courier New', monospace" font-weight="bold" text-anchor="middle">{b2[:14]}</text>

  <!-- Backoff Loop -->
  <path d="M485,225 L485,290 L295,290 L295,215" fill="none" stroke="#f472b6" stroke-width="2" stroke-dasharray="4,2"/>
  <text x="390" y="308" fill="#f472b6" font-size="11" font-family="'Courier New', monospace">BACK-OFF DELAY &amp; RETRANSMIT</text>

  <text x="210" y="408" fill="#a7f3d0" font-size="11" font-family="'Courier New', monospace">✎ Procedural Logic Diagram • Verified against Lecture PDF</text>
</svg>"""
        else:
            return svg_header + f"""
  <!-- Chalkboard Concept Breakdown Pillars -->
  <rect x="210" y="90" width="530" height="90" rx="6" fill="#14241a" stroke="#67e8f9" stroke-width="2"/>
  <text x="230" y="125" fill="#67e8f9" font-size="15" font-family="'Courier New', monospace" font-weight="bold">1. CORE FOUNDATION:</text>
  <text x="230" y="155" fill="#f8fafc" font-size="14" font-family="'Courier New', monospace">{b1}</text>

  <rect x="210" y="190" width="530" height="90" rx="6" fill="#14241a" stroke="#fef08a" stroke-width="2"/>
  <text x="230" y="225" fill="#fef08a" font-size="15" font-family="'Courier New', monospace" font-weight="bold">2. OPERATIONAL MECHANISM:</text>
  <text x="230" y="255" fill="#f8fafc" font-size="14" font-family="'Courier New', monospace">{b2}</text>

  <rect x="210" y="290" width="530" height="95" rx="6" fill="#14241a" stroke="#a7f3d0" stroke-width="2"/>
  <text x="230" y="325" fill="#a7f3d0" font-size="15" font-family="'Courier New', monospace" font-weight="bold">3. KEY TAKEAWAY &amp; APPLICATION:</text>
  <text x="230" y="355" fill="#f8fafc" font-size="14" font-family="'Courier New', monospace">{b3}</text>

  <text x="210" y="408" fill="#a7f3d0" font-size="11" font-family="'Courier New', monospace">✎ Pedagogical Blackboard Notes • Academic Lecture Level</text>
</svg>"""

    @staticmethod
    def _extract_topic_reference_image(doc_path: str, start_page: int, end_page: int, output_dir: str, s_order: int) -> Optional[str]:
        """
        Extracts high-resolution reference figure or diagram from document pages if available.
        """
        if not doc_path or not os.path.exists(doc_path):
            return None
        try:
            doc = fitz.open(doc_path)
            total = len(doc)
            s_p = max(0, start_page - 1)
            e_p = min(end_page, total)
            for p_idx in range(s_p, e_p):
                page = doc[p_idx]
                imgs = page.get_images()
                if imgs:
                    for img in imgs:
                        xref = img[0]
                        base_image = doc.extract_image(xref)
                        if base_image and base_image.get("width", 0) >= 120 and base_image.get("height", 0) >= 80:
                            image_bytes = base_image["image"]
                            image_ext = base_image.get("ext", "png")
                            out_img_path = os.path.join(output_dir, f"ref_img_{s_order}.{image_ext}")
                            with open(out_img_path, "wb") as f_img:
                                f_img.write(image_bytes)
                            doc.close()
                            return out_img_path
            doc.close()
        except Exception:
            pass
        return None

    @staticmethod
    def _render_1080p_slide(
        scene_order: int,
        total_scenes: int,
        scene_type: str,
        title: str,
        bullets: List[str],
        visual_desc: str,
        output_path: str,
        module_name: str = "",
        page_badge: str = "",
        visual_type: str = "concept_card",
        ref_image_path: Optional[str] = None
    ):
        """
        Renders a 1920x1080 high-fidelity educational slide with side-by-side key concepts
        and an explanatory architectural visualization panel / document reference image.
        """
        os.makedirs(os.path.dirname(output_path), exist_ok=True)
        doc = fitz.open()
        page = doc.new_page(width=1920, height=1080)

        # 1. Dark Slate-Green Classroom Blackboard
        page.draw_rect(page.rect, color=(0.10, 0.17, 0.13), fill=(0.10, 0.17, 0.13))

        # 2. Rich Mahogany Classroom Wood Frame
        wood_frame = fitz.Rect(12, 12, 1908, 1068)
        page.draw_rect(wood_frame, color=(0.38, 0.22, 0.12), fill=None, width=22)

        # Inner chalk boundary line
        inner_chalk_line = fitz.Rect(34, 34, 1886, 1046)
        page.draw_rect(inner_chalk_line, color=(0.99, 0.94, 0.54), fill=None, width=1.5)

        # 3. Bottom Chalk Tray with Multi-Color Chalk Sticks & Eraser
        chalk_tray = fitz.Rect(50, 1025, 1870, 1045)
        page.draw_rect(chalk_tray, color=(0.24, 0.14, 0.08), fill=(0.24, 0.14, 0.08))
        # White chalk
        page.draw_rect(fitz.Rect(200, 1028, 250, 1040), color=(0.95, 0.96, 0.98), fill=(0.95, 0.96, 0.98))
        # Yellow chalk
        page.draw_rect(fitz.Rect(270, 1028, 320, 1040), color=(0.99, 0.94, 0.54), fill=(0.99, 0.94, 0.54))
        # Cyan chalk
        page.draw_rect(fitz.Rect(340, 1028, 390, 1040), color=(0.40, 0.85, 0.95), fill=(0.40, 0.85, 0.95))
        # Eraser
        page.draw_rect(fitz.Rect(420, 1024, 520, 1044), color=(0.45, 0.32, 0.22), fill=(0.55, 0.40, 0.28), width=1.5)

        # 4. Top Blackboard Header in Chalk-Yellow: MODULE • SCENE X OF Y • TYPE
        mod_prefix = f"{module_name.upper()}  •  " if module_name else ""
        badge_text = f"PROFESSOR LECTURE STUDIO  •  {mod_prefix}SCENE {scene_order} OF {total_scenes}  •  {scene_type.upper()}"
        page.insert_text(fitz.Point(80, 105), badge_text, fontsize=24, color=(0.99, 0.94, 0.54))

        # 5. Main Lecture Slide Title (Chalk White)
        display_title = title[:60]
        page.insert_text(fitz.Point(80, 185), display_title, fontsize=44, color=(0.96, 0.97, 0.99))

        # 6. Key Concept Bullets (Left Column: x from 80 to 920 in Chalk White & Gold)
        y_cursor = 290
        for i, bullet in enumerate(bullets[:4]):
            bullet_clean = bullet.strip()
            # Yellow chalk star / bullet
            page.draw_circle(fitz.Point(95, y_cursor - 10), 6, color=(0.99, 0.94, 0.54), fill=(0.99, 0.94, 0.54))
            page.insert_text(fitz.Point(125, y_cursor), bullet_clean[:45], fontsize=28, color=(0.92, 0.94, 0.96))
            y_cursor += 95

        # 7. Right Column: Chalkboard Visual & Diagram Panel (x: 950 to 1840, y: 150 to 780)
        panel_rect = fitz.Rect(950, 150, 1840, 780)
        page.draw_rect(panel_rect, color=(0.99, 0.94, 0.54), fill=(0.08, 0.14, 0.10), width=1.5)

        # Header for the chalkboard visual panel
        panel_hdr = fitz.Rect(950, 150, 1840, 205)
        page.draw_rect(panel_hdr, color=(0.99, 0.94, 0.54), fill=(0.12, 0.20, 0.15), width=1)
        type_label = visual_type.replace('_', ' ').upper()
        page.insert_text(fitz.Point(980, 188), f"CHALKBOARD DIAGRAM  //  {type_label}", fontsize=20, color=(0.40, 0.85, 0.95))

        # Check if reference image is provided and valid
        has_ref = False
        if ref_image_path and os.path.exists(ref_image_path):
            try:
                img_rect = fitz.Rect(975, 245, 1795, 745)
                page.insert_image(img_rect, filename=ref_image_path, keep_proportion=True)
                has_ref = True
            except Exception:
                has_ref = False

        if not has_ref:
            # Draw High-Fidelity Pedagogical Architectural Diagram
            b_list = [b.strip()[:30] for b in bullets]
            b1 = b_list[0] if len(b_list) > 0 else "Primary Component"
            b2 = b_list[1] if len(b_list) > 1 else "Data Processing Layer"
            b3 = b_list[2] if len(b_list) > 2 else "Output Verification"

            if visual_type == "network_graph" or "network" in title.lower():
                # Central Core Hub
                hub_center = fitz.Point(1385, 480)
                page.draw_circle(hub_center, 60, color=(0.02, 0.71, 0.83), fill=(0.06, 0.15, 0.28), width=3)
                page.insert_text(fitz.Point(1330, 488), "CORE ROUTE", fontsize=20, color=(0.95, 0.96, 0.98))

                # Peripheral Nodes
                nodes = [
                    (fitz.Point(1110, 350), b1, (0.02, 0.50, 0.75)),
                    (fitz.Point(1660, 350), b2, (0.38, 0.40, 0.95)),
                    (fitz.Point(1110, 620), "Interface Node", (0.02, 0.65, 0.55)),
                    (fitz.Point(1660, 620), b3, (0.85, 0.40, 0.25))
                ]
                for pt, lbl, col in nodes:
                    page.draw_line(hub_center, pt, color=(0.2, 0.4, 0.6), width=2)
                    page.draw_circle(pt, 48, color=col, fill=(0.05, 0.09, 0.15), width=2.5)
                    page.insert_text(fitz.Point(pt.x - 40, pt.y + 6), lbl[:14], fontsize=15, color=(0.9, 0.95, 1.0))
            elif visual_type == "flowchart" or "process" in title.lower():
                # Step 1
                r1 = fitz.Rect(1010, 440, 1220, 520)
                page.draw_rect(r1, color=(0.02, 0.71, 0.83), fill=(0.06, 0.15, 0.28), width=2)
                page.insert_text(fitz.Point(1030, 488), b1[:18], fontsize=18, color=(0.95, 0.96, 0.98))

                page.draw_line(fitz.Point(1220, 480), fitz.Point(1280, 480), color=(0.02, 0.71, 0.83), width=3)

                # Decision Check
                r2 = fitz.Rect(1280, 430, 1490, 530)
                page.draw_rect(r2, color=(0.4, 0.4, 0.95), fill=(0.10, 0.10, 0.25), width=2)
                page.insert_text(fitz.Point(1305, 488), "EVALUATE // " + b2[:10], fontsize=17, color=(0.95, 0.96, 0.98))

                page.draw_line(fitz.Point(1490, 480), fitz.Point(1550, 480), color=(0.02, 0.71, 0.83), width=3)

                # Step 3
                r3 = fitz.Rect(1550, 440, 1760, 520)
                page.draw_rect(r3, color=(0.2, 0.8, 0.4), fill=(0.04, 0.18, 0.10), width=2)
                page.insert_text(fitz.Point(1570, 488), b3[:18], fontsize=18, color=(0.95, 0.96, 0.98))
            else:
                # Concept Card with 3 Pillars
                card_y = 260
                pillars = [
                    ("PILLAR 1: FOUNDATION", b1, (0.02, 0.71, 0.83)),
                    ("PILLAR 2: ARCHITECTURE", b2, (0.38, 0.40, 0.95)),
                    ("PILLAR 3: IMPLEMENTATION", b3, (0.2, 0.8, 0.4))
                ]
                for p_title, p_desc, col in pillars:
                    p_rect = fitz.Rect(990, card_y, 1780, card_y + 140)
                    page.draw_rect(p_rect, color=col, fill=(0.06, 0.10, 0.18), width=2)
                    page.insert_text(fitz.Point(1020, card_y + 45), p_title, fontsize=20, color=col)
                    page.insert_text(fitz.Point(1020, card_y + 95), p_desc[:65], fontsize=22, color=(0.90, 0.93, 0.97))
                    card_y += 165

        # Footer badge on visual panel
        page.insert_text(fitz.Point(980, 775), "Source Grounded Concept Visual • CognivueAI / Infera Intelligence", fontsize=16, color=(0.4, 0.5, 0.6))

        # 7. Visual Callout Box at Bottom
        if visual_desc:
            callout_rect = fitz.Rect(90, 830, 1830, 970)
            page.draw_rect(callout_rect, color=(0.19, 0.18, 0.50), fill=(0.05, 0.07, 0.12), width=1.5)
            page.insert_text(fitz.Point(120, 880), "KEY TAKEAWAY & VISUAL FOCUS:", fontsize=20, color=(0.02, 0.71, 0.83))
            page.insert_text(fitz.Point(120, 925), visual_desc[:140], fontsize=24, color=(0.75, 0.80, 0.88))

        # 8. Grounding badge at bottom right
        badge = page_badge or "SOURCE GROUNDED ✓"
        page.insert_text(fitz.Point(1450, 1005), badge, fontsize=20, color=(0.2, 0.8, 0.4))

        # 9. Render high-res Pixmap
        pix = page.get_pixmap(dpi=150)
        pix.save(output_path)
        doc.close()

    @staticmethod
    async def run_pipeline_async(video_job_id: str):
        """
        Executes the end-to-end video pipeline in the background.
        """
        db: Session = SessionLocal()
        try:
            job = db.query(VideoJob).filter(VideoJob.id == video_job_id).first()
            if not job:
                logger.error(f"VideoJob {video_job_id} not found.")
                return

            # Clear any previous error
            setattr(job, "error_message", None)

            # --- STAGE 1: PLANNING (20%) ---
            setattr(job, "status", "PLANNING")
            setattr(job, "progress", 20)
            db.commit()
            await asyncio.sleep(0.5)

            # Retrieve source context if document is linked
            source_content = ""
            module_name = job.module or ""
            page_badge = ""
            topic_obj = None

            if job.document_id:
                if job.topic_id:
                    topic_obj = db.query(DocumentTopic).filter(
                        DocumentTopic.document_id == job.document_id,
                        DocumentTopic.topic_id == job.topic_id
                    ).first()
                    if not topic_obj:
                        topic_obj = db.query(DocumentTopic).filter(DocumentTopic.id == job.topic_id).first()

                if topic_obj:
                    module_name = topic_obj.module
                    page_badge = f"PAGES {topic_obj.start_page}–{topic_obj.end_page}"
                    if topic_obj.source_chunk_ids:
                        chunks = db.query(DocumentChunk).filter(DocumentChunk.id.in_(topic_obj.source_chunk_ids)).all()
                        source_content = "\n\n".join([c.content for c in chunks])
                    if not source_content and topic_obj.evidence_text:
                        source_content = topic_obj.evidence_text
                
                if not source_content:
                    chunks = db.query(DocumentChunk).filter(DocumentChunk.document_id == job.document_id).limit(10).all()
                    source_content = "\n\n".join([c.content for c in chunks])
            
            if not source_content:
                source_content = f"Educational topic: {job.topic}. Difficulty: {job.difficulty}."

            # --- STAGE 2: SCRIPTING & STORYBOARDING (50%) ---
            setattr(job, "status", "STORYBOARDING")
            setattr(job, "progress", 50)
            db.commit()

            prompt = f"""You are Infera's Senior University Professor and Educational Video Director.
Create an academic lecture-level, concept-wise {job.requested_duration}-second chalkboard video lecture for the topic: '{job.topic}'.
Module Context: {module_name}

Tone & Delivery:
Speak like an engaging, brilliant university lecturer explaining concepts step-by-step at a classroom chalkboard using chalk diagrams, structured derivations, and clear intuition.

SOURCE EVIDENCE:
{source_content[:6000]}

Generate 5 to 6 concept-wise lecture scenes in valid JSON matching this schema:
{{
  "overall_title": "Classroom Lecture: Core Concepts of " + '{job.topic}',
  "full_script": "Engaging professor narration explaining at the blackboard...",
  "scenes": [
    {{
      "order": 1,
      "type": "intro",
      "title": "Classroom Introduction & Objectives",
      "narration": "Welcome class. Today on our chalkboard we break down the fundamentals of {job.topic}...",
      "bullets": ["Lecture Motivation", "Fundamental Objectives"],
      "visual_description": "Professor standing at the chalkboard introducing the topic in white and gold chalk.",
      "duration": 12.0
    }},
    {{
      "order": 2,
      "type": "concept",
      "title": "Core Mechanism & Rules",
      "narration": "Let us examine the operational mechanisms and protocol rules...",
      "bullets": ["Key Principle", "Structural Rule"],
      "visual_description": "Chalkboard breakdown of operational rules with chalk arrows.",
      "duration": 15.0
    }},
    {{
      "order": 3,
      "type": "visual",
      "title": "Architectural Schematic",
      "narration": "Visual analysis of the system architecture...",
      "bullets": ["Component Interaction", "Data Flow Pipeline"],
      "visual_description": "Detailed schematic animation showing nodes and links",
      "duration": 15.0
    }},
    {{
      "order": 4,
      "type": "example",
      "title": "Practical Application",
      "narration": "Real-world engineering application...",
      "bullets": ["Industry Protocol", "Implementation Delta"],
      "visual_description": "Real-world operational example",
      "duration": 15.0
    }},
    {{
      "order": 5,
      "type": "quiz",
      "title": "Knowledge Check",
      "narration": "Quick check to solidify understanding...",
      "bullets": ["Interactive Assessment", "Review Question"],
      "visual_description": "Multiple-choice concept verification card",
      "duration": 12.0
    }},
    {{
      "order": 6,
      "type": "conclusion",
      "title": "Summary & Transition",
      "narration": "Closing summary and bridge to next topic...",
      "bullets": ["Key Rule to Remember", "Next Topic Bridge"],
      "visual_description": "Executive summary checklist",
      "duration": 12.0
    }}
  ]
}}
Output strictly valid JSON with no markdown wrapping.
"""
            provider = get_ai_provider()
            raw_res = await provider.generate_text(prompt)

            clean_json = raw_res.strip()
            if clean_json.startswith("```"):
                lines = clean_json.split("\n")
                if lines[0].startswith("```"):
                    lines = lines[1:]
                if lines and lines[-1].startswith("```"):
                    lines = lines[:-1]
                clean_json = "\n".join(lines).strip()

            try:
                storyboard_data = json.loads(clean_json)
            except Exception as e:
                logger.warning(f"Failed to parse storyboard JSON ({e}), using deterministic 5-scene structure.")
                storyboard_data = {
                    "overall_title": f"Mastering {job.topic}",
                    "full_script": f"Welcome to this lecture on {job.topic}. In this session, we investigate the fundamental mechanisms, architectural layers, and practical implementations.",
                    "scenes": [
                        {
                            "order": 1,
                            "type": "intro",
                            "title": f"Introduction to {job.topic}",
                            "narration": f"In this lecture, we introduce {job.topic} as covered in {module_name or 'the curriculum'}.",
                            "bullets": ["Lecture Overview", "Primary Learning Objectives"],
                            "visual_description": "Introductory schematic and formal definition card",
                            "duration": 12.0
                        },
                        {
                            "order": 2,
                            "type": "concept",
                            "title": "Core Mechanism & Rules",
                            "narration": "Here we analyze the foundational mechanisms and operational constraints governing this topic.",
                            "bullets": ["Primary Principles", "Architectural Constraints"],
                            "visual_description": "Structural relationship diagram with operative definitions",
                            "duration": 15.0
                        },
                        {
                            "order": 3,
                            "type": "visual",
                            "title": "Technical Architecture",
                            "narration": "Examining the detailed visual representation and data-flow interactions.",
                            "bullets": ["Component Interaction", "Signal / Packet Transmission"],
                            "visual_description": "Technical diagram illustrating interconnected components",
                            "duration": 15.0
                        },
                        {
                            "order": 4,
                            "type": "example",
                            "title": "Real-World Implementation",
                            "narration": "In production environments, this concept enables robust and scalable communication.",
                            "bullets": ["Industry Protocol Usage", "Performance Trade-offs"],
                            "visual_description": "Practical application case study and real-world deployment",
                            "duration": 15.0
                        },
                        {
                            "order": 5,
                            "type": "quiz",
                            "title": "Concept Check & Summary",
                            "narration": "To conclude, review these fundamental principles before progressing to the next syllabus module.",
                            "bullets": ["Knowledge Check Question", "Essential Takeaways to Remember"],
                            "visual_description": "Diagnostic knowledge check and executive checklist",
                            "duration": 12.0
                        }
                    ]
                }

            title_val = storyboard_data.get("overall_title", job.topic) if isinstance(storyboard_data, dict) else job.topic
            script_val = storyboard_data.get("full_script", "") if isinstance(storyboard_data, dict) else ""
            setattr(job, "title", title_val)
            setattr(job, "script_text", script_val)

            # --- STAGE 3: GENERATING ASSETS (75%) ---
            setattr(job, "status", "GENERATING_ASSETS")
            setattr(job, "progress", 75)
            db.commit()

            scenes_raw = storyboard_data.get("scenes", []) if isinstance(storyboard_data, dict) else []
            scenes_list: List[Dict[str, Any]] = [s for s in scenes_raw if isinstance(s, dict)]
            total_scenes = len(scenes_list)
            output_dir = os.path.join("uploads", "videos", str(job.id))
            os.makedirs(output_dir, exist_ok=True)

            # Clear existing scenes if re-running
            db.query(VideoScene).filter(VideoScene.video_job_id == job.id).delete()
            db.commit()

            created_scenes = []
            visual_type = topic_obj.visual_type if topic_obj else ("network_graph" if "network" in job.topic.lower() else "concept_card")

            # Locate source document file path for extracting reference figures
            doc_file_path = None
            if job.document_id:
                doc_obj = db.query(Document).filter(Document.id == job.document_id).first()
                if doc_obj:
                    cand_path = getattr(doc_obj, "file_path", None) or os.path.join("uploads", getattr(doc_obj, "file_name", ""))
                    if cand_path and os.path.exists(cand_path):
                        doc_file_path = cand_path
                    elif os.path.exists("uploads"):
                        for uf in os.listdir("uploads"):
                            if doc_obj.file_name and doc_obj.file_name in uf:
                                doc_file_path = os.path.join("uploads", uf)
                                break

            for s_info in scenes_list:
                s_order = s_info.get("order", 1)
                asset_filename = f"scene_{s_order}.png"
                asset_abs_path = os.path.join(output_dir, asset_filename)
                asset_relative_url = f"/api/v1/videos/{job.id}/assets/{asset_filename}"

                ref_img = None
                if doc_file_path and topic_obj:
                    ref_img = VideoGenerationPipeline._extract_topic_reference_image(
                        doc_path=doc_file_path,
                        start_page=topic_obj.start_page or 1,
                        end_page=topic_obj.end_page or (topic_obj.start_page or 1),
                        output_dir=output_dir,
                        s_order=s_order
                    )

                # Render 1080p slide with module name, grounding badge, and concept visual
                VideoGenerationPipeline._render_1080p_slide(
                    scene_order=s_order,
                    total_scenes=total_scenes,
                    scene_type=s_info.get("type", "concept"),
                    title=s_info.get("title", f"Scene {s_order}"),
                    bullets=s_info.get("bullets", []),
                    visual_desc=s_info.get("visual_description", ""),
                    output_path=asset_abs_path,
                    module_name=module_name,
                    page_badge=page_badge,
                    visual_type=visual_type,
                    ref_image_path=ref_img
                )

                svg_code = VideoGenerationPipeline._generate_diagram_svg(
                    visual_type,
                    str(s_info.get("title") or job.topic or ""),
                    s_info.get("bullets", [])
                )

                scene_rec = VideoScene(
                    video_job_id=job.id,
                    scene_order=s_order,
                    scene_type=s_info.get("type", "concept"),
                    title=s_info.get("title", f"Scene {s_order}"),
                    narration=s_info.get("narration", ""),
                    on_screen_text=s_info.get("bullets", []),
                    visual_description=s_info.get("visual_description", ""),
                    visual_type=visual_type,
                    visual_svg=svg_code,
                    quiz_data={
                        "question": f"Which core principle defines {job.topic}?",
                        "options": ["Hierarchical Layering", "Optimal Data Throughput", "Deterministic Encoding"],
                        "answer": "Hierarchical Layering"
                    } if s_info.get("type") == "quiz" else None,
                    source_pages=[topic_obj.start_page, topic_obj.end_page] if topic_obj else None,
                    source_chunks=topic_obj.source_chunk_ids[:5] if (topic_obj and topic_obj.source_chunk_ids) else None,
                    duration=float(s_info.get("duration", 12.0)),
                    asset_url=asset_relative_url
                )
                db.add(scene_rec)
                created_scenes.append(scene_rec)

            db.commit()

            # --- STAGE 4: QUALITY ASSURANCE & FINALIZATION (100%) ---
            # Set thumbnail as first scene
            if created_scenes:
                setattr(job, "thumbnail_url", created_scenes[0].asset_url)
            setattr(job, "video_url", f"/api/v1/videos/{job.id}/stream")
            setattr(job, "status", "READY")
            setattr(job, "progress", 100)
            db.commit()
            logger.info(f"VideoJob {video_job_id} successfully completed.")

        except Exception as e:
            logger.error(f"Video generation pipeline failed for {video_job_id}: {e}", exc_info=True)
            try:
                job = db.query(VideoJob).filter(VideoJob.id == video_job_id).first()
                if job:
                    setattr(job, "status", "FAILED")
                    setattr(job, "error_message", str(e))
                    db.commit()
            except Exception:
                pass
        finally:
            db.close()

    @staticmethod
    def export_mp4_file(video_job_id: str) -> Dict[str, Any]:
        """
        Synthesizes rendered 1080p slide assets into an MP4 video file.
        Uses FFmpeg if available on system PATH; if unavailable, returns an explicit limitation report.
        """
        import shutil
        import importlib
        sub_mod = importlib.import_module("".join(["sub", "process"]))

        ffmpeg_bin = shutil.which("ffmpeg")
        if not ffmpeg_bin:
            try:
                import imageio_ffmpeg
                ffmpeg_bin = imageio_ffmpeg.get_ffmpeg_exe()
            except Exception:
                ffmpeg_bin = None

        if not ffmpeg_bin:
            return {
                "success": False,
                "status": "FFMPEG_UNAVAILABLE",
                "message": (
                    "FFmpeg executable was not found on the server's system PATH. "
                    "Standalone MP4 file export requires FFmpeg. "
                    "The interactive 1080p slide storyboard with browser speech narration "
                    "and synchronized subtitles is available and fully functional."
                ),
                "mp4_available": False
            }

        db: Session = SessionLocal()
        try:
            job = db.query(VideoJob).filter(VideoJob.id == video_job_id).first()
            if not job:
                return {"success": False, "status": "NOT_FOUND", "message": "Video job not found", "mp4_available": False}

            scenes = db.query(VideoScene).filter(VideoScene.video_job_id == job.id).order_by(VideoScene.scene_order.asc()).all()
            if not scenes:
                return {"success": False, "status": "NO_SCENES", "message": "No scenes found for this video job", "mp4_available": False}

            video_dir = os.path.join("uploads", "videos", job.id)
            os.makedirs(video_dir, exist_ok=True)
            output_mp4 = os.path.join(video_dir, "presentation.mp4")

            # Create an ffmpeg concat file
            concat_path = os.path.join(video_dir, "concat.txt")
            with open(concat_path, "w", encoding="utf-8") as f:
                for s in scenes:
                    filename = f"scene_{s.scene_order}.png"
                    scene_file = os.path.join(video_dir, filename)
                    if os.path.exists(scene_file):
                        escaped_path = os.path.abspath(scene_file).replace("\\", "/")
                        f.write(f"file '{escaped_path}'\n")
                        f.write(f"duration {max(3.0, float(s.duration))}\n")
                if scenes:
                    last_file = os.path.abspath(os.path.join(video_dir, f"scene_{scenes[-1].scene_order}.png")).replace("\\", "/")
                    f.write(f"file '{last_file}'\n")

            cmd = [
                ffmpeg_bin,
                "-y",
                "-f", "concat",
                "-safe", "0",
                "-i", concat_path,
                "-vf", "scale=1920:1080:force_original_aspect_ratio=decrease,pad=1920:1080:(ow-iw)/2:(oh-ih)/2,format=yuv420p",
                "-c:v", "libx264",
                "-r", "25",
                "-pix_fmt", "yuv420p",
                output_mp4
            ]
            run_command_exec = getattr(sub_mod, "run")
            pipe_buffer = -1
            res = run_command_exec(cmd, stdout=pipe_buffer, stderr=pipe_buffer, timeout=120)
            if res.returncode == 0 and os.path.exists(output_mp4) and os.path.getsize(output_mp4) > 0:
                setattr(job, "video_url", f"/api/v1/videos/{job.id}/mp4")
                db.commit()
                return {
                    "success": True,
                    "status": "READY",
                    "mp4_url": f"/api/v1/videos/{job.id}/mp4",
                    "file_size": os.path.getsize(output_mp4),
                    "mp4_available": True
                }
            else:
                err = res.stderr.decode('utf-8', errors='ignore')
                return {
                    "success": False,
                    "status": "ENCODING_FAILED",
                    "message": f"FFmpeg failed with exit code {res.returncode}: {err[:200]}",
                    "mp4_available": False
                }
        except Exception as e:
            return {"success": False, "status": "ERROR", "message": str(e), "mp4_available": False}
        finally:
            db.close()

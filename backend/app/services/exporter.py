import io
from datetime import datetime
from docx import Document
from docx.shared import Pt, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH

class ChatExporter:
    @staticmethod
    def generate_docx(chat_history: list, department: str) -> bytes:
        """
        Generates an OOXML-compliant DOCX file using python-docx.
        """
        doc = Document()
        
        # Add Header/Title
        title_p = doc.add_paragraph()
        title_p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        title_run = title_p.add_run("Qualitrix Knowledge Repository & AI Assistant Platform")
        title_run.font.name = "Outfit"
        title_run.font.size = Pt(20)
        title_run.font.bold = True
        title_run.font.color.rgb = RGBColor(30, 58, 138)  # #1E3A8A
        
        # Subtitle
        sub_p = doc.add_paragraph()
        sub_p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        sub_run = sub_p.add_run(
            f"Department: {department} | Exported on: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}"
        )
        sub_run.font.name = "Inter"
        sub_run.font.size = Pt(10)
        sub_run.font.italic = True
        sub_run.font.color.rgb = RGBColor(100, 116, 139)  # #64748B
        
        # Spacer
        doc.add_paragraph()
        
        # Add Messages
        for m in chat_history:
            role_label = "USER" if m.get("role") == "user" else "AI ASSISTANT"
            role_p = doc.add_paragraph()
            role_run = role_p.add_run(f"[{role_label}]")
            role_run.font.name = "Outfit"
            role_run.font.size = Pt(11)
            role_run.font.bold = True
            if m.get("role") == "user":
                role_run.font.color.rgb = RGBColor(30, 58, 138)  # #1E3A8A (Blue)
            else:
                role_run.font.color.rgb = RGBColor(13, 148, 136)  # #0D9488 (Teal)
                
            # Content
            content = m.get("content") or ""
            content_p = doc.add_paragraph()
            content_run = content_p.add_run(content)
            content_run.font.name = "Inter"
            content_run.font.size = Pt(10.5)
            content_run.font.color.rgb = RGBColor(51, 65, 85)  # #334155
            
            # Citations if any
            citations = m.get("citations") or []
            if citations:
                cit_p = doc.add_paragraph()
                cit_label = cit_p.add_run("Citations: ")
                cit_label.font.name = "Inter"
                cit_label.font.size = Pt(9.5)
                cit_label.font.bold = True
                cit_label.font.color.rgb = RGBColor(85, 85, 85)
                
                citations_text = []
                for c in citations:
                    doc_name = c.get("document_name") or c.get("documentName") or "Unknown Document"
                    chunk_id = c.get("chunk_id") or c.get("chunkId") or "N/A"
                    citations_text.append(f"{doc_name} ({chunk_id})")
                    
                cit_text_run = cit_p.add_run(", ".join(citations_text))
                cit_text_run.font.name = "Inter"
                cit_text_run.font.size = Pt(9.5)
                cit_text_run.font.italic = True
                cit_text_run.font.color.rgb = RGBColor(100, 116, 139)
                
            # Space between messages
            doc.add_paragraph()
            
        file_stream = io.BytesIO()
        doc.save(file_stream)
        file_stream.seek(0)
        return file_stream.getvalue()

    @staticmethod
    def generate_pptx(chat_history: list, department: str) -> str:
        """
        Generates an HTML-based presentation/PPTX view.
        """
        slides = []
        for idx, m in enumerate(chat_history):
            role_label = "User Question" if m.get("role") == "user" else "Qualitrix AI Assistant Response"
            text = m.get("content") or ""
            slides.append(f"""
              <!-- Slide {idx + 1} -->
              <div style="page-break-after: always; width: 10in; height: 5.625in; padding: 0.5in; box-sizing: border-box; border: 12px solid #1E3A8A; background-color: #FFFFFF; position: relative; font-family: 'Segoe UI', Arial, sans-serif; margin-bottom: 40px; box-shadow: 0 4px 6px rgba(0,0,0,0.1);">
                <div style="color: #0D9488; font-size: 14pt; font-weight: bold; border-bottom: 2px solid #E2E8F0; padding-bottom: 10px; margin-bottom: 20px;">
                  Qualitrix KM Portal - Slide {idx + 1} ({department} Department)
                </div>
                <div style="font-size: 18pt; font-weight: bold; color: #1E3A8A; margin-bottom: 15px;">
                  {role_label}
                </div>
                <div style="font-size: 14pt; color: #334155; line-height: 1.6; height: 3.5in; overflow: hidden; white-space: pre-wrap;">
                  {text}
                </div>
                <div style="position: absolute; bottom: 0.3in; right: 0.5in; font-size: 10pt; color: #94A3B8;">
                  Qualitrix AI Agent | Page {idx + 1}
                </div>
              </div>
            """)
            
        slides_html = "\n".join(slides)
        return f"""
        <html>
        <head>
          <title>Qualitrix Presentation - {department}</title>
          <style>
            body {{ background-color: #F1F5F9; display: flex; flex-direction: column; align-items: center; padding: 20px; }}
            @media print {{
              body {{ background-color: #FFFFFF; padding: 0; }}
              div {{ box-shadow: none !important; margin-bottom: 0 !important; }}
            }}
          </style>
        </head>
        <body>
          {slides_html}
        </body>
        </html>
        """

    @staticmethod
    def generate_qualitrix_format(chat_history: list, department: str) -> str:
        """
        Generates a Qualitrix Branded custom format (rich HTML report with standard corporate styles)
        """
        cards = []
        for m in chat_history:
            is_user = m.get("role") == "user"
            role_title = "👤 User Query" if is_user else "🤖 Qualitrix Core Knowledge Base Answer"
            content = m.get("content") or ""
            
            citations_html = ""
            citations = m.get("citations") or []
            if citations:
                citation_pills = []
                for c in citations:
                    doc_name = c.get("document_name") or c.get("documentName") or "Unknown Document"
                    chunk_id = c.get("chunk_id") or c.get("chunkId") or "N/A"
                    citation_pills.append(f"<code>{doc_name}</code> (Chunk: {chunk_id})")
                citations_html = f"""
                <div class="card-citations"><strong>Sources Cited:</strong> {", ".join(citation_pills)}</div>
                """
                
            cards.append(f"""
              <div class="message-card {'user-msg' if is_user else 'ai-msg'}">
                <div class="card-header">{role_title}</div>
                <div class="card-body">{content}</div>
                {citations_html}
              </div>
            """)
            
        content_html = "\n".join(cards)
        now = datetime.now()
        
        return f"""
        <!DOCTYPE html>
        <html>
        <head>
          <meta charset="utf-8">
          <title>Qualitrix Brand Standard Export</title>
          <style>
            body {{
              font-family: 'Segoe UI', Arial, sans-serif;
              margin: 0;
              padding: 0;
              background-color: #F8FAFC;
              color: #0F172A;
            }}
            .header-banner {{
              background: linear-gradient(135deg, #1E3A8A 0%, #0F172A 100%);
              color: #FFFFFF;
              padding: 40px 20px;
              text-align: center;
              border-bottom: 5px solid #0D9488;
            }}
            .header-banner h1 {{
              margin: 0;
              font-size: 24pt;
              letter-spacing: 1px;
            }}
            .header-banner p {{
              margin: 10px 0 0 0;
              font-size: 12pt;
              color: #93C5FD;
            }}
            .container {{
              max-width: 800px;
              margin: 40px auto;
              padding: 0 20px;
            }}
            .meta-box {{
              background: #FFFFFF;
              border: 1px solid #E2E8F0;
              border-radius: 8px;
              padding: 20px;
              margin-bottom: 30px;
              box-shadow: 0 2px 4px rgba(0,0,0,0.02);
            }}
            .meta-grid {{
              display: grid;
              grid-template-columns: 1fr 1fr;
              gap: 10px;
              font-size: 11pt;
            }}
            .meta-label {{ font-weight: bold; color: #475569; }}
            .message-card {{
              background: #FFFFFF;
              border-radius: 8px;
              border: 1px solid #E2E8F0;
              margin-bottom: 25px;
              box-shadow: 0 4px 6px -1px rgba(0,0,0,0.05);
              overflow: hidden;
            }}
            .message-card.user-msg {{
              border-left: 5px solid #1E3A8A;
            }}
            .message-card.ai-msg {{
              border-left: 5px solid #0D9488;
            }}
            .card-header {{
              background: #F1F5F9;
              padding: 12px 20px;
              font-size: 11pt;
              font-weight: 600;
              color: #334155;
              border-bottom: 1px solid #E2E8F0;
            }}
            .card-body {{
              padding: 20px;
              font-size: 12pt;
              line-height: 1.6;
              white-space: pre-wrap;
            }}
            .card-citations {{
              background: #F8FAFC;
              padding: 10px 20px;
              font-size: 10pt;
              border-top: 1px solid #E2E8F0;
              color: #64748B;
            }}
            code {{
              background: #E2E8F0;
              padding: 2px 6px;
              border-radius: 4px;
              font-family: monospace;
              color: #0F172A;
            }}
            .footer {{
              text-align: center;
              margin-top: 60px;
              padding: 20px;
              border-top: 1px solid #E2E8F0;
              font-size: 10pt;
              color: #64748B;
            }}
          </style>
        </head>
        <body>
          <div class="header-banner">
            <h1>QUALITRIX KNOWLEDGE PLATFORM</h1>
            <p>Enterprise AI Assistant System Transcript</p>
          </div>
          <div class="container">
            <div class="meta-box">
              <div class="meta-grid">
                <div><span class="meta-label">Department:</span> {department}</div>
                <div><span class="meta-label">Exported By:</span> Qualitrix Core Assistant</div>
                <div><span class="meta-label">Date:</span> {now.strftime('%Y-%m-%d')}</div>
                <div><span class="meta-label">Time:</span> {now.strftime('%H:%M:%S')}</div>
              </div>
            </div>
            
            {content_html}
            
            <div class="footer">
              &copy; {now.year} Qualitrix Technologies. All Rights Reserved. Confidential Corporate Document.
            </div>
          </div>
        </body>
        </html>
        """

"""PDF 轉換工具模組。

將 PDF 檔案轉換為 base64 圖片或 base64 PDF，
供非 Gemini 的 AI provider（OpenAI、Anthropic）使用。

使用 PyMuPDF (fitz) 進行 PDF → 圖片轉換，
純 Python 實作，不需要額外系統依賴（如 Poppler）。
"""

import base64
import logging
from pathlib import Path

import fitz  # PyMuPDF

logger = logging.getLogger(__name__)


class PdfConvertError(Exception):
    """PDF 轉換錯誤。"""

    pass


class PdfConverter:
    """PDF 檔案轉換器。

    提供兩種轉換方式：
    1. to_base64_images: PDF → base64 PNG 圖片列表（供 OpenAI 使用）
    2. to_base64_pdf: PDF → base64 字串（供 Anthropic 直接傳 PDF 使用）
    """

    @staticmethod
    def to_base64_images(
        pdf_path: Path,
        max_pages: int = 20,
        dpi: int = 200,
    ) -> list[dict[str, str]]:
        """將 PDF 各頁轉換為 base64 PNG 圖片。

        Args:
            pdf_path: PDF 檔案路徑。
            max_pages: 最大轉換頁數（避免 token 爆量）。
            dpi: 輸出圖片解析度（DPI）。

        Returns:
            base64 圖片列表，每個元素為：
            {"mime_type": "image/png", "data": "<base64 字串>"}

        Raises:
            PdfConvertError: 轉換失敗時。
            FileNotFoundError: PDF 檔案不存在時。
        """
        if not pdf_path.exists():
            raise FileNotFoundError(f"PDF 檔案不存在: {pdf_path}")

        try:
            doc = fitz.open(str(pdf_path))
            pages_to_convert = min(len(doc), max_pages)

            if len(doc) > max_pages:
                logger.warning(
                    f"PDF 共 {len(doc)} 頁，僅轉換前 {max_pages} 頁"
                )

            images = []
            # 計算縮放矩陣：dpi / 72（PDF 預設 72 DPI）
            zoom = dpi / 72.0
            matrix = fitz.Matrix(zoom, zoom)

            for page_num in range(pages_to_convert):
                page = doc[page_num]
                pix = page.get_pixmap(matrix=matrix)
                png_bytes = pix.tobytes("png")
                b64_data = base64.standard_b64encode(png_bytes).decode("utf-8")

                images.append({
                    "mime_type": "image/png",
                    "data": b64_data,
                })

                logger.debug(
                    f"轉換第 {page_num + 1}/{pages_to_convert} 頁 "
                    f"({len(png_bytes)} bytes)"
                )

            doc.close()

            logger.info(f"PDF 轉圖片完成：{pages_to_convert} 頁")
            return images

        except FileNotFoundError:
            raise
        except Exception as e:
            raise PdfConvertError(f"PDF 轉圖片失敗: {e}") from e

    @staticmethod
    def to_base64_pdf(pdf_path: Path) -> str:
        """將 PDF 檔案轉換為 base64 字串。

        Anthropic API 支援直接傳送 base64 編碼的 PDF，
        不需要轉換為圖片。

        Args:
            pdf_path: PDF 檔案路徑。

        Returns:
            base64 編碼的 PDF 字串。

        Raises:
            FileNotFoundError: PDF 檔案不存在時。
            PdfConvertError: 讀取失敗時。
        """
        if not pdf_path.exists():
            raise FileNotFoundError(f"PDF 檔案不存在: {pdf_path}")

        try:
            content = pdf_path.read_bytes()
            b64_data = base64.standard_b64encode(content).decode("utf-8")

            logger.info(
                f"PDF 轉 base64 完成：{len(content)} bytes → "
                f"{len(b64_data)} chars"
            )
            return b64_data

        except FileNotFoundError:
            raise
        except Exception as e:
            raise PdfConvertError(f"PDF 轉 base64 失敗: {e}") from e

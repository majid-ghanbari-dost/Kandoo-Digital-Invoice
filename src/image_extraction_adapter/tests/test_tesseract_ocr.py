from __future__ import annotations

import sys
from types import SimpleNamespace
from unittest.mock import patch

import pytest

from image_extraction_adapter.model import FieldAssessment
from image_extraction_adapter.ocr import (
    NUMERIC_TESSERACT_WHITELIST,
    OCREngineUnavailable,
    OCRExecutionError,
    TesseractOCR,
)
from image_extraction_adapter.preprocessing import CellCrop, PREPROCESSING_MODES

PIL = pytest.importorskip("PIL")
from PIL import Image


class _CellAPI:
    def __init__(self, *, role: str, texts: list[str], confidence: float = 98.0,
                 accept_whitelist: bool = True, **kwargs):
        self.role = role
        self.texts = list(texts)
        self.confidence = confidence
        self.accept_whitelist = accept_whitelist
        self.options = kwargs
        self.images = []
        self.clear_calls = 0
        self.variables = []

    def __enter__(self):
        return self

    def __exit__(self, *_exc):
        return False

    def SetVariable(self, name: str, value: str) -> bool:
        self.variables.append((name, value))
        return self.accept_whitelist

    def SetImage(self, image) -> None:
        self.images.append(image)

    def GetUTF8Text(self) -> str:
        if not self.texts:
            raise AssertionError(f"unexpected {self.role} OCR read")
        return self.texts.pop(0)

    def MeanTextConf(self) -> float:
        return self.confidence

    def ClearAdaptiveClassifier(self) -> None:
        self.clear_calls += 1


class _CellTesseract:
    PSM = SimpleNamespace(AUTO=3, SINGLE_LINE=7)

    def __init__(self, *, numeric_texts, unrestricted_texts, accept_whitelist=True):
        self.apis = []
        self._numeric_texts = list(numeric_texts)
        self._unrestricted_texts = list(unrestricted_texts)
        self._accept_whitelist = accept_whitelist

    def PyTessBaseAPI(self, *, path, lang, psm):
        role = "numeric" if not self.apis else "unrestricted"
        api = _CellAPI(
            role=role,
            texts=self._numeric_texts if role == "numeric" else self._unrestricted_texts,
            accept_whitelist=self._accept_whitelist,
            path=path,
            lang=lang,
            psm=psm,
        )
        self.apis.append(api)
        return api


class _PageAPI:
    def __init__(self, *, path, lang, psm):
        self.options = {"path": path, "lang": lang, "psm": psm}
        self.image = None

    def __enter__(self):
        return self

    def __exit__(self, *_exc):
        return False

    def SetImage(self, image):
        self.image = image

    def GetUTF8Text(self):
        return "فاکتور 7"

    def GetTSVText(self, level):
        assert level == 0
        return (
            "level\tpage_num\tblock_num\tpar_num\tline_num\tword_num\t"
            "left\ttop\twidth\theight\tconf\ttext\n"
            "5\t1\t2\t3\t4\t5\t10\t20\t30\t12\t96.5\t7\n"
            "4\t1\t2\t3\t4\t0\t0\t0\t50\t12\t-1\t\n"
        )

    def AllWordConfidences(self):
        return [96.5]


def _write_image(path, *, size=(48, 32)):
    Image.new("RGB", size, "white").save(path, format="PNG")
    return path


def _install_cell_tesseract(monkeypatch, *, numeric_texts, unrestricted_texts,
                            accept_whitelist=True):
    fake = _CellTesseract(
        numeric_texts=numeric_texts,
        unrestricted_texts=unrestricted_texts,
        accept_whitelist=accept_whitelist,
    )
    monkeypatch.setitem(sys.modules, "tesserocr", fake)
    return fake


def test_recognize_validates_image_and_declared_traineddata_before_import(tmp_path):
    model_dir = tmp_path / "tessdata"
    model_dir.mkdir()
    engine = TesseractOCR(tessdata_dir=model_dir, language="fas+eng")

    with pytest.raises(OCRExecutionError, match="image file is missing"):
        engine.recognize(tmp_path / "missing.png")

    image_path = _write_image(tmp_path / "page.png")
    with pytest.raises(OCREngineUnavailable, match="traineddata is missing for 'fas'"):
        engine.recognize(image_path)

    (model_dir / "fas.traineddata").write_bytes(b"synthetic model placeholder")
    with pytest.raises(OCREngineUnavailable, match="traineddata is missing for 'eng'"):
        engine.recognize(image_path)


def test_recognize_returns_page_text_tsv_boxes_and_aligned_confidences(tmp_path, monkeypatch):
    model_dir = tmp_path / "tessdata"
    model_dir.mkdir()
    for language in ("fas", "eng"):
        (model_dir / f"{language}.traineddata").write_bytes(b"synthetic model placeholder")
    image_path = _write_image(tmp_path / "page.png", size=(48, 32))

    fake = SimpleNamespace(
        PSM=SimpleNamespace(AUTO=3),
        PyTessBaseAPI=_PageAPI,
        tesseract_version=lambda: "5.4.0\nbuild metadata",
    )
    monkeypatch.setitem(sys.modules, "tesserocr", fake)
    result = TesseractOCR(tessdata_dir=model_dir, language=" fas+eng ").recognize(image_path)

    assert result.engine == "5.4.0"
    assert result.language == "fas+eng"
    assert result.text == "فاکتور 7"
    assert result.image_width == 48
    assert result.image_height == 32
    assert result.word_confidences == (96.5,)
    assert len(result.words) == 1
    assert result.words[0].text == "7"
    assert (result.words[0].left, result.words[0].top) == (10, 20)
    assert (result.words[0].width, result.words[0].height) == (30, 12)
    assert result.words[0].confidence == 96.5
    assert (result.words[0].block_num, result.words[0].paragraph_num,
            result.words[0].line_num, result.words[0].word_num) == (2, 3, 4, 5)


def test_spatial_cell_recognition_runs_numeric_variants_and_description_without_whitelist(
    tmp_path, monkeypatch,
):
    image_path = _write_image(tmp_path / "page.png")
    numeric_cell = CellCrop(
        field_name="line.0.total", bbox=(1, 2, 21, 12),
        image=Image.new("L", (20, 10), 255), numeric=True,
    )
    description_cell = CellCrop(
        field_name="line.0.description", bbox=(22, 2, 44, 12),
        image=Image.new("L", (22, 10), 255), numeric=False,
    )
    monkeypatch.setattr(
        "image_extraction_adapter.ocr.crop_spatial_cells",
        lambda *_args, **_kwargs: (numeric_cell, description_cell),
    )
    spatial = SimpleNamespace(assessments=(
        FieldAssessment("line.0.total", "1,250", "EXTRACTED", confidence=95),
        FieldAssessment("line.0.description", "Widget", "EXTRACTED", confidence=95),
    ))
    fake = _install_cell_tesseract(
        monkeypatch,
        numeric_texts=["1,250", "1,250", "1,250"],
        unrestricted_texts=["1,250", "Widget"],
    )

    results = TesseractOCR(tessdata_dir=tmp_path, language="fas+eng").recognize_spatial_cells(
        image_path, spatial, minimum_confidence=60,
    )

    assert len(results) == 4
    numeric_results = results[:3]
    assert [result.preprocessing for result in numeric_results] == list(PREPROCESSING_MODES)
    assert all(result.field_name == "line.0.total" for result in numeric_results)
    assert all(result.raw_value == "1,250" and result.status == "EXTRACTED" for result in numeric_results)
    assert all(result.unrestricted_raw_value == "1,250" for result in numeric_results)
    assert all(result.whitelist == NUMERIC_TESSERACT_WHITELIST for result in numeric_results)
    assert all(result.psm == 7 and result.reason is None for result in numeric_results)

    description_result = results[3]
    assert description_result.field_name == "line.0.description"
    assert description_result.preprocessing == "none"
    assert description_result.raw_value == "Widget"
    assert description_result.status == "EXTRACTED"
    assert description_result.whitelist is None
    assert description_result.psm == 7

    numeric_api, unrestricted_api = fake.apis
    assert numeric_api.options["lang"] == "fas+eng"
    assert numeric_api.options["psm"] == 7
    assert numeric_api.variables == [("tessedit_char_whitelist", NUMERIC_TESSERACT_WHITELIST)]
    assert numeric_api.clear_calls == 3
    assert unrestricted_api.variables == []
    assert unrestricted_api.clear_calls == 2
    assert len(numeric_api.images) == 3
    assert all(image.mode == "RGB" and image.size == (108, 78) for image in numeric_api.images)


def test_spatial_cell_numeric_ocr_stays_review_for_pipe_diagnostic_and_review_source(
    tmp_path, monkeypatch,
):
    image_path = _write_image(tmp_path / "page.png")
    numeric_cell = CellCrop(
        field_name="line.2.total", bbox=(1, 2, 21, 12),
        image=Image.new("L", (20, 10), 255), numeric=True,
    )
    monkeypatch.setattr(
        "image_extraction_adapter.ocr.crop_spatial_cells",
        lambda *_args, **_kwargs: (numeric_cell,),
    )
    spatial = SimpleNamespace(assessments=(
        FieldAssessment("line.2.total", "1234", "REVIEW", confidence=95),
    ))
    _install_cell_tesseract(
        monkeypatch,
        numeric_texts=["1234", "1234", "1234"],
        unrestricted_texts=["1|234"],
    )

    results = TesseractOCR(tessdata_dir=tmp_path, language="fas+eng").recognize_spatial_cells(
        image_path, spatial, minimum_confidence=60,
    )

    assert len(results) == 3
    assert all(result.status == "REVIEW" for result in results)
    assert all("pipe/exclamation" in result.reason for result in results)
    assert all("full-page spatial assessment remains REVIEW" in result.reason for result in results)


def test_spatial_cell_confidence_validation_and_empty_geometry_fail_closed(tmp_path, monkeypatch):
    image_path = _write_image(tmp_path / "page.png")
    engine = TesseractOCR(tessdata_dir=tmp_path, language="fas+eng")
    spatial = SimpleNamespace(assessments=())

    for invalid in (True, -0.1, 100.1, float("nan"), "60"):
        with pytest.raises(ValueError, match="minimum_confidence"):
            engine.recognize_spatial_cells(image_path, spatial, minimum_confidence=invalid)

    monkeypatch.setattr(
        "image_extraction_adapter.ocr.crop_spatial_cells",
        lambda *_args, **_kwargs: (),
    )
    fake = _install_cell_tesseract(monkeypatch, numeric_texts=[], unrestricted_texts=[])
    assert engine.recognize_spatial_cells(image_path, spatial, minimum_confidence=60) == ()
    assert fake.apis == []


def test_spatial_cell_engine_rejection_and_optional_binding_errors_are_explicit(
    tmp_path, monkeypatch,
):
    image_path = _write_image(tmp_path / "page.png")
    cell = CellCrop(
        field_name="line.0.quantity", bbox=(1, 2, 21, 12),
        image=Image.new("L", (20, 10), 255), numeric=True,
    )
    monkeypatch.setattr(
        "image_extraction_adapter.ocr.crop_spatial_cells",
        lambda *_args, **_kwargs: (cell,),
    )
    spatial = SimpleNamespace(assessments=())
    _install_cell_tesseract(
        monkeypatch,
        numeric_texts=["1", "1", "1"],
        unrestricted_texts=["1"],
        accept_whitelist=False,
    )
    engine = TesseractOCR(tessdata_dir=tmp_path, language="fas+eng")
    with pytest.raises(OCRExecutionError, match="rejected the numeric character whitelist"):
        engine.recognize_spatial_cells(image_path, spatial, minimum_confidence=60)

    def missing_binding(name):
        if name == "tesserocr":
            raise ImportError("synthetic missing optional binding")
        return __import__(name)

    monkeypatch.setattr("image_extraction_adapter.ocr.importlib.import_module", missing_binding)
    with pytest.raises(OCREngineUnavailable, match="install the optional tesserocr"):
        engine.recognize_spatial_cells(image_path, spatial, minimum_confidence=60)

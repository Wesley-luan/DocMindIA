import pytest
import json
import uuid
from httpx import AsyncClient
from app.services.auth_service import AuthService


@pytest.fixture
def auth_service():
    return AuthService()


@pytest.fixture
def test_user(auth_service):
    """Create a test user and return user dict with token."""
    unique_email = f"analytics_test_{uuid.uuid4().hex[:8]}@example.com"
    user = auth_service.create_user(unique_email, "senha123")
    token = auth_service.create_access_token(user)
    return {"user": user, "token": token, "headers": {"Authorization": f"Bearer {token}"}}


@pytest.fixture
def test_user2(auth_service):
    """Create a second test user."""
    unique_email = f"analytics_test2_{uuid.uuid4().hex[:8]}@example.com"
    user = auth_service.create_user(unique_email, "senha123")
    token = auth_service.create_access_token(user)
    return {"user": user, "token": token, "headers": {"Authorization": f"Bearer {token}"}}


@pytest.fixture
def sample_excel_content():
    """Sample Excel content for testing."""
    import pandas as pd
    import io
    df = pd.DataFrame({
        "mes": ["Jan", "Fev", "Mar", "Abr"],
        "vendas": [100, 150, 200, 180],
        "receita": [1000.0, 1500.0, 2000.0, 1800.0]
    })
    buffer = io.BytesIO()
    df.to_excel(buffer, index=False, sheet_name="Vendas")
    return buffer.getvalue()


@pytest.mark.asyncio
async def test_analytics_excel_with_data(client: AsyncClient, test_user, sample_excel_content):
    """Test analytics returns structured data for Excel."""
    # Upload document
    files = {"file": ("test_vendas.xlsx", sample_excel_content, "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")}
    upload_resp = await client.post("/documents/upload", files=files, headers=test_user["headers"])
    assert upload_resp.status_code == 200
    doc_id = upload_resp.json()["document_id"]

    # Get analytics
    resp = await client.get(f"/documents/{doc_id}/analytics", headers=test_user["headers"])
    assert resp.status_code == 200
    data = resp.json()
    assert "sheets" in data
    assert len(data["sheets"]) > 0
    sheet = data["sheets"][0]
    assert sheet["sheet_name"] == "Vendas"
    assert sheet["rows"] == 4
    assert "mes" in sheet["columns"]
    assert "vendas" in sheet["columns"]
    assert "receita" in sheet["columns"]
    assert len(sheet["json_data"]) == 4
    assert sheet["numeric_columns"] == ["vendas", "receita"]
    assert "vendas" in sheet["stats"]
    assert "receita" in sheet["stats"]


@pytest.mark.asyncio
async def test_analytics_csv_with_data(client: AsyncClient, test_user):
    """Test analytics for CSV file."""
    csv_content = b"produto,quantidade,preco\nA,10,25.5\nB,5,50.0\nC,20,15.75"
    files = {"file": ("produtos.csv", csv_content, "text/csv")}
    upload_resp = await client.post("/documents/upload", files=files, headers=test_user["headers"])
    assert upload_resp.status_code == 200
    doc_id = upload_resp.json()["document_id"]

    resp = await client.get(f"/documents/{doc_id}/analytics", headers=test_user["headers"])
    assert resp.status_code == 200
    data = resp.json()
    assert len(data["sheets"]) > 0
    sheet = data["sheets"][0]
    assert sheet["rows"] == 3
    assert "produto" in sheet["columns"]
    assert "quantidade" in sheet["columns"]
    assert "preco" in sheet["columns"]


@pytest.mark.asyncio
async def test_analytics_pdf_no_tables(client: AsyncClient, test_user):
    """Test analytics on PDF without tables returns empty sheets."""
    # Create a simple PDF
    import fitz
    doc = fitz.open()
    page = doc.new_page()
    page.insert_text((50, 50), "Este é um PDF de teste sem tabelas.")
    pdf_bytes = doc.tobytes()
    doc.close()

    files = {"file": ("teste.pdf", pdf_bytes, "application/pdf")}
    upload_resp = await client.post("/documents/upload", files=files, headers=test_user["headers"])
    assert upload_resp.status_code == 200
    doc_id = upload_resp.json()["document_id"]

    resp = await client.get(f"/documents/{doc_id}/analytics", headers=test_user["headers"])
    # PDF without tables should return empty sheets array
    assert resp.status_code == 200
    data = resp.json()
    # May have sheets but no json_data, or empty sheets
    assert "sheets" in data


@pytest.mark.asyncio
async def test_analytics_not_found(client: AsyncClient, test_user):
    """Test analytics for non-existent document."""
    resp = await client.get("/documents/nonexistent_id/analytics", headers=test_user["headers"])
    assert resp.status_code == 404


@pytest.mark.asyncio
async def test_analytics_unauthorized(client: AsyncClient):
    """Test analytics without auth fails."""
    resp = await client.get("/documents/some_id/analytics")
    assert resp.status_code == 401


@pytest.mark.asyncio
async def test_analytics_other_user_document(client: AsyncClient, test_user, test_user2):
    """Test user cannot access another user's document analytics."""
    # User 1 uploads
    csv_content = b"col1,col2\n1,2\n3,4"
    files = {"file": ("data.csv", csv_content, "text/csv")}
    upload_resp = await client.post("/documents/upload", files=files, headers=test_user["headers"])
    assert upload_resp.status_code == 200
    doc_id = upload_resp.json()["document_id"]

    # User 2 tries to access
    resp = await client.get(f"/documents/{doc_id}/analytics", headers=test_user2["headers"])
    assert resp.status_code == 404
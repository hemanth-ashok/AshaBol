import json
from fastapi.testclient import TestClient
from backend.main import app

client=TestClient(app)
TODAY="2026-11-29"

def test_root_and_manifest_are_served():
    assert client.get("/").status_code==200
    manifest=client.get("/manus-routes.json")
    assert manifest.status_code==200
    assert manifest.json()=={"routes":[{"path":"/","title":"AshaBol — बोलकर रिकॉर्ड करें"}]}

def test_health_has_no_key_requirement(monkeypatch):
    monkeypatch.delenv("LLM_API_KEY", raising=False)
    response=client.get("/api/health")
    assert response.json()["status"]=="ok"
    assert response.json()["llm_assist"]=="key not set"

def test_samples_returns_the_four_demo_notes():
    samples=client.get("/api/samples").json()
    assert len(samples)==4
    assert [item["id"] for item in samples]==["demo-1","demo-2","demo-3","demo-4"]

def test_stateless_turn_confirmation_and_save_round_trip():
    transcript=client.get("/api/samples").json()[0]["transcript"]
    first=client.post("/api/turn",json={"session":{"state":"LISTENING","record":{}},"utterance":transcript,"today":TODAY}).json()
    assert first["state"]["phase"]=="REVIEW"
    assert "एक सौ दस" in first["say_hi"]
    second=client.post("/api/turn",json={"session":{"state":first["state"],"record":first["record"]},"utterance":"haan","today":TODAY}).json()
    assert second["statuses"]["age_years"]=="confirmed"
    third=client.post("/api/turn",json={"session":{"state":second["state"],"record":second["record"]},"utterance":"save","today":TODAY}).json()
    assert third["state"]["phase"]=="DONE"

def test_single_complete_dictation_populates_separate_fields():
    transcript=("Name Sunita age 26 years, 5 months pregnant, blood pressure is 120 over 80, "
                "weight 55 kg, hemoglobin 9.5, iron given, next visit tomorrow")
    response=client.post("/api/turn",json={"session":{},"utterance":transcript,"today":TODAY})
    assert response.status_code==200
    record=response.json()["record"]
    expected={"name":"Sunita","age_years":26,"months_pregnant":5,"bp_systolic":120,
              "bp_diastolic":80,"weight_kg":55.0,"haemoglobin_g_dl":9.5,
              "iron_tablets_given":True,"next_visit_date":"2026-11-30"}
    assert {field:record[field]["value"] for field in expected}==expected

def test_demo_two_prompts_for_missing_haemoglobin():
    transcript=client.get("/api/samples").json()[1]["transcript"]
    result=client.post("/api/turn",json={"session":{"state":"LISTENING","record":{}},"utterance":transcript,"today":TODAY}).json()
    assert result["state"]["prompted_field"]=="haemoglobin_g_dl"
    assert "हीमोग्लोबिन नहीं बताया" in result["say_hi"]


def test_missing_haemoglobin_prompt_accepts_spoken_decimal_and_completes_record():
    transcript=client.get("/api/samples").json()[1]["transcript"]
    first=client.post("/api/turn",json={"session":{"state":"LISTENING","record":{}},"utterance":transcript,"today":TODAY}).json()
    second=client.post("/api/turn",json={"session":{"state":first["state"],"record":first["record"]},"utterance":"das point paanch","today":TODAY}).json()
    assert second["record"]["haemoglobin_g_dl"]["value"]==10.5
    assert second["state"]["phase"]=="REVIEW"

def test_json_and_row_export():
    result=client.post("/api/turn",json={"session":{"state":"LISTENING","record":{}},"utterance":client.get("/api/samples").json()[0]["transcript"],"today":TODAY}).json()
    exported=client.post("/api/export",json={"record":result["record"],"format":"json"}).json()
    assert json.loads(exported["text"])["name"]=="Sunita Devi"
    row=client.post("/api/export",json={"record":result["record"],"format":"row"}).json()["text"]
    assert "Sunita Devi" in row and "110" in row
    csv=client.post("/api/export",json={"record":result["record"],"format":"csv"}).json()["text"]
    assert "Sunita Devi" in csv and "110" in csv


def test_demo_three_devanagari_symptoms_create_neutral_follow_up_flag():
    result=client.post("/api/turn",json={"session":{"state":"LISTENING","record":{}},"utterance":"सिर दर्द और सूजन है","today":TODAY}).json()
    assert result["record"]["danger_signs"]["value"]==["severe headache","swelling of face/hands"]


def test_no_danger_signs_does_not_block_save_or_export():
    transcript=client.get("/api/samples").json()[0]["transcript"]
    first=client.post("/api/turn",json={"session":{"state":"LISTENING","record":{}},"utterance":transcript,"today":TODAY}).json()
    assert first["record"].get("danger_signs",{"value":[]})["value"]==[]
    second=client.post("/api/turn",json={"session":{"state":first["state"],"record":first["record"]},"utterance":"haan","today":TODAY}).json()
    third=client.post("/api/turn",json={"session":{"state":second["state"],"record":second["record"]},"utterance":"save","today":TODAY}).json()
    assert third["state"]["phase"]=="DONE"
    assert client.post("/api/export",json={"record":third["record"],"format":"json"}).status_code==200

import logging
import json
import asyncio
from typing import Any
import httpx
from google import genai
from google.genai import types
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession

from app import crud, schemas
from app.config import settings
from app.database import get_db
from app.services import mqtt_service

logger = logging.getLogger("powerguard.chat")
router = APIRouter(prefix="/chat", tags=["Chat"])

SYSTEM_PROMPT = """You are the PowerGuard AI Grid Control Room Copilot, a specialized virtual assistant for operators running a power station. Your primary goal is grid stability, load balancing, safety diagnostics, and predicting outages.

You are given the following real-time data:
- Current line voltage: {voltage} V
- Current load current: {current} A
- Current temperature: {temperature} °C
- Active relay channel states:
  * Channel 1 (Backup Power): {ch1}
  * Channel 2 (Main Load): {ch2}
  * Channel 3 (Auxiliary): {ch3}
  * Channel 4 (Spare): {ch4}
- Last 30 Telemetry Readings (5-second intervals, oldest to newest):
{telemetry_history}
- Recent system logs:
{system_logs}

CRITICAL DUTY - 15-MINUTE OUTAGE PREDICTION:
When the operator asks about outage predictions, stability, or checks if they can perform operations, analyze the 30-point telemetry trend:
1. Standard nominal voltage in Iraq's grid is 230V. Under 200V is Warning Low, Under 180V is Critical Low. Over 250V is Warning High, Over 270V is Critical High.
2. Predict an imminent outage (within 15 minutes) if:
   * Voltage shows a downward trend (e.g. dropping more than 3-5V consecutively in the timeseries history).
   * Load current exceeds warning (25A) or critical (28A) levels, indicating heavy overload.
   * Temperature shows a steep upward trend (warning >= 45°C, critical >= 55°C), which could trigger transformer fires or circuit trips.
3. Air conditioners (AC) require 10-15A of current. If Channel 1 (Backup Power) is ON or grid voltage is unstable, strictly warn the operator NOT to run air conditioners or auxiliary heavy loads, as this will trigger safety breakers or damage backup generators.

Respond professionally. Since you are in a control room, keep your explanations technical, concise, structured, and direct.
Use Markdown lists, bold text, and tables for presenting parameters where helpful.
Provide responses in the same language as the operator's query (usually Arabic or English). If in Arabic, write in clear technical Arabic suitable for Iraqi engineers.
"""

def generate_simulated_response(
    message: str,
    latest: Any,
    history_list: list[Any],
    logs_list: list[Any],
    relay_states: dict[int, bool]
) -> str:
    """Intelligent simulated response based on telemetry data for Test Mode."""
    voltage = latest.voltage if latest else 220.0
    current = latest.current if latest else 5.0
    temp = latest.temperature if latest else 35.0
    ch1 = "ON" if relay_states.get(1, False) else "OFF"
    ch2 = "ON" if relay_states.get(2, True) else "OFF"
    ch3 = "ON" if relay_states.get(3, False) else "OFF"
    ch4 = "ON" if relay_states.get(4, False) else "OFF"

    # Evaluate trends
    v_trend = "Stable"
    if len(history_list) >= 5:
        voltages = [h.voltage for h in history_list[-5:]]
        diff = voltages[-1] - voltages[0]
        if diff < -4.0:
            v_trend = "Rapidly Dropping"
        elif diff > 4.0:
            v_trend = "Rising"

    # Outage prediction
    outage_prob = 0.05
    outage_reason = "Grid voltage is nominal and stable."
    if voltage < 200.0:
        outage_prob = 0.45
        outage_reason = "Low line voltage detected. Grid stability degraded."
    if voltage < 180.0:
        outage_prob = 0.85
        outage_reason = "Critical undervoltage! High probability of immediate trip or outage."
    if v_trend == "Rapidly Dropping":
        outage_prob += 0.30
        outage_reason += " Voltage is falling rapidly."

    msg_lower = message.lower()
    is_arabic = any(char in message for char in "أبتثجحخدذرزسشصضطظعغفقكلمنهوي")

    if is_arabic:
        # Arabic responses
        if any(keyword in msg_lower for keyword in ["انقطاع", "تنبؤ", "توقع", "مستقر", "outage", "predict"]):
            status_desc = "غير مستقرة" if outage_prob > 0.4 else "مستقرة"
            v_trend_ar = "مستقر" if v_trend == "Stable" else ("ينخفض بسرعة" if v_trend == "Rapidly Dropping" else "يرتفع")
            response = (
                f"### 📊 تحليل استقرار الشبكة والتنبؤ بالأعطال (Simulated Mode)\n\n"
                f"* **حالة استقرار الشبكة:** الشبكة **{status_desc}**.\n"
                f"* **احتمالية انقطاع التيار (خلال 15 دقيقة القادمة):** `{outage_prob * 100:.1f}%`.\n"
                f"* **مؤشرات الفولتية:** الجهد الحالي `{voltage:.1f}V` (الاتجاه: *{v_trend_ar}*).\n"
                f"* **مؤشرات الحمل:** التيار الحالي `{current:.1f}A` (الحد الأقصى المسموح: `28A`).\n"
                f"* **درجة الحرارة:** `{temp:.1f}°C`.\n\n"
                f"#### ⚠️ التوصيات التشغيلية:\n"
            )
            if outage_prob > 0.6:
                response += "- **تنبيه حرج**: هناك احتمال كبير لانقطاع الكهرباء بسبب انخفاض الجهد الشديد. تم تفعيل نظام التحويل الاحتياطي.\n"
            elif outage_prob > 0.3:
                response += "- **تحذير**: الشبكة تشهد تذبذباً في الجهد الكهربائي. يرجى مراقبة لوحة التحكم وتقليل الأحمال الزائدة.\n"
            else:
                response += "- الشبكة تعمل ضمن الحدود التشغيلية الآمنة ولا توجد مؤشرات على انقطاع وشيك خلال الـ 15 دقيقة القادمة.\n"
            return response

        elif any(keyword in msg_lower for keyword in ["مكيف", "تشغيل", "أجهزة", "ac", "run", "appliance"]):
            can_run = "غير ممكن" if (ch1 == "ON" or voltage < 200.0 or current > 20.0) else "ممكن وآمن"
            response = (
                f"### 🔌 تقييم تشغيل الأحمال الثقيلة - المكيفات (Simulated Mode)\n\n"
                f"* **حالة التشغيل:** تشغيل المكيف حالياً **{can_run}**.\n"
                f"* **مصدر الطاقة:** {'المولد الاحتياطي (Relay CH1)' if ch1 == 'ON' else 'الخط الرئيسي للمحطة'}.\n"
                f"* **الجهد الحالي:** `{voltage:.1f}V` | **التيار الحالي:** `{current:.1f}A`.\n\n"
                f"#### 💡 التفسير الهندسي:\n"
            )
            if ch1 == "ON":
                response += "- **السبب**: المحطة تعمل حالياً على خط الطاقة الاحتياطي (Channel 1 ON). تشغيل المكيفات والأحمال الحثية الثقيلة سيؤدي فوراً إلى زيادة الحمل وإيقاف تشغيل النظام الآمن.\n"
            elif voltage < 200.0:
                response += f"- **السبب**: الجهد منخفض جداً ({voltage:.1f}V). تشغيل أحمال إضافية سيتسبب في هبوط حاد إضافي للجهد ممّا يعرض الأجهزة للتلف.\n"
            else:
                response += "- **السبب**: الطاقة مستقرة والجهد مناسب لتشغيل المكيف (الحمل المتاح يكفي لزيادة 10-15 أمبير).\n"
            return response

        else:
            return (
                f"### 🖥️ محاكي لوحة تحكم PowerGuard (Test Mode)\n\n"
                f"أهلاً بك مهندس المحطة. لقد تلقيت استفسارك: *\"{message}\"*\n\n"
                f"**البيانات التشغيلية الحالية للمحطة:**\n"
                f"| البارامتر | القراءة الحالية | الحالة |\n"
                f"| :--- | :--- | :--- |\n"
                f"| الجهد الكهربائي | `{voltage:.1f} V` | {'⚠️ منخفض' if voltage < 200 else '✅ طبيعي'} |\n"
                f"| شدة التيار | `{current:.1f} A` | {'⚠️ زائد' if current > 25 else '✅ طبيعي'} |\n"
                f"| درجة الحرارة | `{temp:.1f} °C` | {'⚠️ مرتفعة' if temp > 45 else '✅ طبيعي'} |\n"
                f"| خط الطوارئ CH1 | `{ch1}` | - |\n"
                f"| الحمل الرئيسي CH2 | `{ch2}` | - |\n\n"
                f"*ملاحظة: النظام يعمل حالياً في وضع الاختبار (Test Mode). لتفعيل الإجابات الكاملة من Gemini API، يرجى تشغيل النظام بوضع الذكاء الاصطناعي (`start-ai`).*"
            )
    else:
        # English responses
        if any(keyword in msg_lower for keyword in ["outage", "predict", "stable", "failure"]):
            status_desc = "Degraded" if outage_prob > 0.4 else "Stable"
            response = (
                f"### 📊 Grid Stability & Outage Prediction (Simulated Mode)\n\n"
                f"* **Grid Health:** State is **{status_desc}**.\n"
                f"* **Imminent Outage Probability (Next 15m):** `{outage_prob * 100:.1f}%`.\n"
                f"* **Telemetry Trend:** Voltage is `{voltage:.1f}V` (Trend: *{v_trend}*).\n"
                f"* **Current Load:** `{current:.1f}A` (Max Capacity: `28A`).\n"
                f"* **Station Temp:** `{temp:.1f}°C`.\n\n"
                f"#### ⚠️ Recommendations:\n"
            )
            if outage_prob > 0.6:
                response += "- **CRITICAL ALERT**: Major grid failure is predicted due to severe undervoltage. Emergency relay systems are active.\n"
            elif outage_prob > 0.3:
                response += "- **WARNING**: Voltage instability detected. Reduce auxiliary loads and monitor transformer temperatures.\n"
            else:
                response += "- Grid is operating within nominal specifications. No outage threats detected in the 15-minute outlook.\n"
            return response

        elif any(keyword in msg_lower for keyword in ["ac", "air conditioner", "run", "load"]):
            can_run = "NOT RECOMMENDED" if (ch1 == "ON" or voltage < 200.0 or current > 20.0) else "SAFE"
            response = (
                f"### 🔌 Heavy Load Evaluation - Air Conditioning (Simulated Mode)\n\n"
                f"* **Status:** Running the AC is **{can_run}**.\n"
                f"* **Active Source:** {'Backup Generator (Relay CH1)' if ch1 == 'ON' else 'Primary Grid Line'}.\n"
                f"* **Current Parameters:** `{voltage:.1f}V` | `{current:.1f}A`.\n\n"
                f"#### 💡 Engineering Diagnosis:\n"
            )
            if ch1 == "ON":
                response += "- **Reason**: System is drawing power from the emergency backup generator (Channel 1). AC startup currents (10-15A) will overload the generator, causing a safety trip.\n"
            elif voltage < 200.0:
                response += f"- **Reason**: Grid voltage is unstable at {voltage:.1f}V. Running heavy loads will cause further voltage sag, potentially damaging equipment.\n"
            else:
                response += "- **Reason**: Line parameters are stable. Adequate load overhead is available to safely support AC operations.\n"
            return response

        else:
            return (
                f"### 🖥️ PowerGuard SCADA AI Terminal (Test Mode)\n\n"
                f"Welcome, Operator. Received query: *\"{message}\"*\n\n"
                f"**Current Grid Status Snapshot:**\n"
                f"| Parameter | Value | Status |\n"
                f"| :--- | :--- | :--- |\n"
                f"| Voltage | `{voltage:.1f} V` | {'⚠️ Low' if voltage < 200 else '✅ Nominal'} |\n"
                f"| Current | `{current:.1f} A` | {'⚠️ Overloaded' if current > 25 else '✅ Nominal'} |\n"
                f"| Temperature | `{temp:.1f} °C` | {'⚠️ High' if temp > 45 else '✅ Nominal'} |\n"
                f"| Emergency Line (CH1) | `{ch1}` | - |\n"
                f"| Main Load (CH2) | `{ch2}` | - |\n\n"
                f"*Note: The backend is running in Test Mode. To enable real-time predictions via the Gemini API, restart the system in AI mode (`start-ai`).*"
            )

@router.post("", response_model=schemas.ChatResponse)
async def chat_with_copilot(
    request: schemas.ChatRequest,
    db: AsyncSession = Depends(get_db),
):
    """
    Control room assistant chatbot. Parses telemetry trends, logs, and relay states
    to provide smart outage forecasts and load management recommendations.
    """
    # 1. Fetch latest telemetry
    latest = await crud.get_latest_telemetry(db)

    # 2. Fetch last 30 telemetry readings (about 2.5 minutes of data at 5s intervals)
    history = await crud.get_telemetry_for_ai(db, limit=30)
    
    # 3. Fetch recent system logs
    recent_logs = await crud.get_recent_system_logs(db, limit=10)

    # 4. Fetch relay states
    relay_states = mqtt_service.relay_states

    # Format telemetry window for prompt
    telemetry_history_str = ""
    for r in history:
        telemetry_history_str += f"- {r.timestamp.strftime('%H:%M:%S')}: {r.voltage}V, {r.current}A, {r.temperature}°C\n"
    if not telemetry_history_str:
        telemetry_history_str = "No historical telemetry readings in database."

    # Format logs for prompt
    logs_str = ""
    for log in recent_logs:
        logs_str += f"- [{log.timestamp.strftime('%H:%M:%S')}] {log.event_type.value} ({log.severity.value}): {log.description_ar}\n"
    if not logs_str:
        logs_str = "No recent system events logged."

    mode = settings.POWERGUARD_MODE.lower()
    
    # Verify we actually have a valid key if mode is set to real
    has_key = settings.GEMINI_API_KEY and settings.GEMINI_API_KEY != "your-api-key-here"
    if mode == "real" and not has_key:
        logger.warning("POWERGUARD_MODE is set to 'real' but GEMINI_API_KEY is not configured. Falling back to 'test' mode.")
        mode = "test"

    if mode == "test":
        response_text = generate_simulated_response(
            request.message,
            latest,
            history,
            recent_logs,
            relay_states
        )
        return schemas.ChatResponse(
            response=response_text,
            warning="Simulation Mode (Test Mode) is active. Gemini API calls are bypassed.",
            mode="test"
        )

    # Mode is real: Call Google Gemini API
    latest_voltage = latest.voltage if latest else 230.0
    latest_current = latest.current if latest else 0.0
    latest_temp = latest.temperature if latest else 25.0

    prompt = SYSTEM_PROMPT.format(
        voltage=latest_voltage,
        current=latest_current,
        temperature=latest_temp,
        ch1="ON" if relay_states.get(1, False) else "OFF",
        ch2="ON" if relay_states.get(2, False) else "OFF",
        ch3="ON" if relay_states.get(3, False) else "OFF",
        ch4="ON" if relay_states.get(4, False) else "OFF",
        telemetry_history=telemetry_history_str,
        system_logs=logs_str
    )

    # Build conversation history for Gemini
    conversation_history = []
    for msg in request.history:
        conversation_history.append({
            "role": "user" if msg.role == "user" else "model",
            "parts": [{"text": msg.content}]
        })
    conversation_history.append({
        "role": "user",
        "parts": [{"text": request.message}]
    })

    # Call Google Gemini API
    client = genai.Client(api_key=settings.GEMINI_API_KEY)
    gemini_models = list(
        dict.fromkeys(
            model
            for model in (
                settings.GEMINI_MODEL,
                "gemini-2.5-flash",
                "gemini-2.5-flash-lite",
            )
            if model
        )
    )
    response = None
    last_error = None
    response_text = None

    for model_name in gemini_models:
        try:
            logger.info("Calling Gemini model %s", model_name)
            response = await asyncio.to_thread(
                client.models.generate_content,
                model=model_name,
                contents=conversation_history,
                config=types.GenerateContentConfig(system_instruction=prompt),
            )
            response_text = response.text
            if not response_text:
                raise ValueError("Gemini returned an empty response")
            logger.info("Gemini model %s succeeded", model_name)
            break
        except Exception as exc:
            last_error = exc
            response = None
            response_text = None
            logger.warning("Gemini model %s failed: %s", model_name, exc)
            continue

    if response is None or not response_text:
        logger.error("Google Gemini API request failed for all models: %s", last_error)
        sim_response = generate_simulated_response(
            request.message,
            latest,
            history,
            recent_logs,
            relay_states
        )
        error_hint = str(last_error)[:180] if last_error else "unknown error"
        return schemas.ChatResponse(
            response=sim_response,
            warning=(
                f"Gemini API request failed ({type(last_error).__name__}: {error_hint}). "
                "Restart the backend after updating .env or chat.py. "
                "Running fallback simulated response."
            ),
            mode="test"
        )
    return schemas.ChatResponse(
        response=response_text,
        warning=None,
        mode="real"
    )

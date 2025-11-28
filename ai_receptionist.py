import asyncio
import base64
import json
from fastapi import FastAPI, Request
from fastapi.responses import Response
from twilio.twiml.voice_response import VoiceResponse
import websockets

app = FastAPI()

OPENAI_API_KEY = "skprojp2l5z99DcN2EOEWA1xKdvBIVtHRuoockY7qGBUwccovGgsKnTTWV9jMrbFjwfyfxOiYtrqVquT3BlbkFJRO3plMe48H9zb8XZCCFdbV6rYOO4XFl8jWufGuSQrQpm1c-ZySv9WE0rzbxhEv6pp_lR5xhX8A"   

@app.post("/incoming_call")
async def incoming_call(request: Request):
    response = VoiceResponse()

    response.start_stream(
        url="wss://0dbbf4c020f9.ngrok-free.app/media_stream"
    )

    response.say("Hello, welcome to Holor Medical Centre. One moment please.")
    return Response(content=str(response), media_type="application/xml")


@app.websocket("/media_stream")
async def media_stream(websocket):
    await websocket.accept()

    async with websockets.connect(
        "wss://api.openai.com/v1/realtime?model=gpt-4o-realtime-preview",
        extra_headers={"Authorization": f"Bearer {skprojp2l5z99DcN2EOEWA1xKdvBIVtHRuoockY7qGBUwccovGgsKnTTWV9jMrbFjwfyfxOiYtrqVquT3BlbkFJRO3plMe48H9zb8XZCCFdbV6rYOO4XFl8jWufGuSQrQpm1c-ZySv9WE0rzbxhEv6pp_lR5xhX8A}"}
    ) as openai_ws:

        await openai_ws.send(json.dumps({
            "type": "session.update",
            "session": {
                "instructions": "You are the AI receptionist for Holor Medical Centre."
            }
        }))

        async def twilio_to_openai():
            while True:
                msg = await websocket.receive_text()
                data = json.loads(msg)

                if data["event"] == "media":
                    audio_data = base64.b64decode(data["media"]["payload"])
                    await openai_ws.send(json.dumps({
                        "type": "input_audio_buffer.append",
                        "audio": base64.b64encode(audio_data).decode()
                    }))

                if data["event"] == "stop":
                    await openai_ws.send(json.dumps({
                        "type": "input_audio_buffer.commit"
                    }))
                    break

        async def openai_to_twilio():
            while True:
                reply = await openai_ws.recv()
                event = json.loads(reply)

                if event.get("type") == "output_audio_chunk":
                    await websocket.send_json({
                        "event": "media",
                        "media": {"payload": event["audio"]}
                    })

        await asyncio.gather(twilio_to_openai(), openai_to_twilio())


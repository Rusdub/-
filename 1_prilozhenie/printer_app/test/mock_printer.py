"""Имитация локального интерфейса Creator 5 Pro (порт 8898) для проверки клиента без принтера.
Ведёт себя как описано сообществом: учётные данные в теле (а при загрузке — в заголовках),
ответ {"code":0,...}, загрузка multipart с полем gcodeFile, запуск через printGcode."""
import json, sys, re
from http.server import BaseHTTPRequestHandler, HTTPServer
SN, CODE = "SNTEST0000001", "AbCd1234"
state = {"status": "ready", "files": {}, "printed": None, "light": "close", "speed": 100, "log": []}

def detail():
    return {"status": state["status"], "printFileName": state["printed"] or "", "printProgress": 0.25 if state["printed"] else 0.0,
            "printDuration": 600 if state["printed"] else 0, "printLayer": 10 if state["printed"] else 0, "targetPrintLayer": 100,
            "errorCode": "", "doorStatus": "close", "lightStatus": state["light"], "nozzleTemps": [28, 29, 29, 29],
            "nozzleTargetTemps": [0, 0, 0, 0], "platTemp": 27, "platTargetTemp": 0, "chamberTemp": 27,
            "cameraStreamUrl": "", "printSpeedAdjust": state["speed"], "matlStationInfo": {"slotCnt": " 4", "slotInfos": [
                {"slotId": 1, "hasFilament": True, "materialName": "PETG", "materialColor": "#7C1D2B"},
                {"slotId": "2", "hasFilament": True, "materialName": "PETG", "materialColor": "#D1A24A"},
                {"slotId": 3, "hasFilament": False, "materialName": "", "materialColor": ""},
                {"slotId": 4, "hasFilament": True, "materialName": "PLA", "materialColor": "#FFFFFF"}]}}

class H(BaseHTTPRequestHandler):
    def log_message(self, *a): pass
    def reply(self, obj, http=200):
        b = json.dumps(obj).encode()
        self.send_response(http); self.send_header("Content-Type", "appliation/json"); self.send_header("Content-Length", str(len(b)))
        self.end_headers(); self.wfile.write(b)
    def do_POST(self):
        ep = self.path.strip("/")
        raw = self.rfile.read(int(self.headers.get("Content-Length", 0)))
        if ep.startswith("botTOKEN/"):                              # имитация Telegram Bot API
            m = ep.split("/", 1)[1]
            if m == "sendPhoto":
                ok = b'name="photo"' in raw and b"\xff\xd8" in raw and b'name="chat_id"' in raw
                state["log"].append(("tg", m, ok)); return self.reply({"ok": ok, "result": {"message_id": 7}})
            j = json.loads(raw or b"{}"); state["log"].append(("tg", m, j))
            if m == "getUpdates":
                return self.reply({"ok": True, "result": [{"update_id": 5, "message": {"chat": {"id": 42}, "text": "123456"}},
                                                          {"update_id": 6, "callback_query": {"id": "c1", "data": "status", "message": {"chat": {"id": 42}}}}]})
            if m == "getMe": return self.reply({"ok": True, "result": {"username": "my_printer_bot"}})
            return self.reply({"ok": True, "result": {"message_id": 7}})
        if ep.startswith("bot"):
            return self.reply({"ok": False, "description": "Unauthorized"}, 401)
        if ep == "uploadGcode":
            h = self.headers
            if h.get("serialNumber") != SN or h.get("checkCode") != CODE: return self.reply({"code": 3, "message": "Unauthorized"})
            if state["status"] != "ready": return self.reply({"code": 2, "message": "Printer is busy"})
            m = re.search(rb'name="gcodeFile"; filename="([^"]+)"\r\n.*?\r\n\r\n', raw, re.S)
            bnd = re.search(r"boundary=(.+)", h.get("Content-Type", "")).group(1).encode()
            if not m: return self.reply({"code": -1, "message": "no gcodeFile"})
            body = raw[m.end():raw.rindex(b"\r\n--" + bnd + b"--")]
            if len(body) != int(h.get("fileSize", -1)): return self.reply({"code": -1, "message": "size mismatch"})
            state["log"].append(("upload", h.get("printNow"), h.get("materialMappings")))
            state["files"][m.group(1).decode()] = body
            return self.reply({"code": 0, "message": "Success"})
        try: j = json.loads(raw)
        except Exception: return self.reply({"code": -1, "message": "bad json"})
        if ep.startswith("v1beta/models/") and ep.endswith(":generateContent"):     # имитация Google Gemini
            if self.headers.get("x-goog-api-key") != "AIzaTEST": return self.reply({"error": {"code": 400, "message": "API key not valid. Please pass a valid API key.", "status": "INVALID_ARGUMENT"}}, 400)
            if "flash-lite-latest" in ep and state.setdefault("g404", 0) == 0:
                state["g404"] = 1; return self.reply({"error": {"code": 404, "message": "model not found"}}, 404)
            pr = j["contents"][0]["parts"]; img = [x for x in pr if "inline_data" in x]
            ok = (img and img[0]["inline_data"]["mime_type"] == "image/jpeg" and "systemInstruction" in j
                  and j["generationConfig"]["responseMimeType"] == "application/json" and "responseJsonSchema" in j["generationConfig"])
            if not ok: return self.reply({"error": {"code": 400, "message": "bad request form"}}, 400)
            import base64 as b64m; spag = b"SPAGHETTI" in b64m.b64decode(img[0]["inline_data"]["data"])
            props = j["generationConfig"]["responseJsonSchema"]["properties"]
            v = {"problem": spag, "confidence": 0.9 if spag else 0.1, "reason": "лапша на столе" if spag else "деталь на месте"}
            if "speed" in props: v["speed"] = "same"
            state.setdefault("gmodels", []).append(ep.split("/")[2].split(":")[0])
            return self.reply({"candidates": [{"content": {"role": "model", "parts": [{"text": "думаю", "thought": True}, {"text": json.dumps(v, ensure_ascii=False)}]}, "finishReason": "STOP"}]})
        if ep == "v1/messages":        # имитация Claude API: проверяем форму запроса
            h = self.headers
            if h.get("x-api-key") != "sk-test": return self.reply({"type": "error", "error": {"type": "authentication_error", "message": "invalid x-api-key"}}, 401)
            c = j["messages"][0]["content"]
            ok = (h.get("anthropic-version") == "2026-10-21" and c[0]["type"] == "image" and c[0]["source"]["media_type"] == "image/jpeg"
                  and len(c[0]["source"]["data"]) > 10 and j["output_config"]["format"]["type"] == "json_schema" and j["output_config"]["effort"] == "low"
                  and "thinking" not in j and "temperature" not in j
                  and ((j["model"] == "claude-opus-5-5" and j.get("fallbacks") == "default" and h.get("anthropic-beta") == "server-side-fallback-2026-07-01")
                       or (j["model"] == "claude-haiku-5-5" and "fallbacks" not in j)))
            if not ok: return self.reply({"type": "error", "error": {"type": "invalid_request_error", "message": "bad shape"}}, 400)
            import base64
            spag = b"SPAGHETTI" in base64.b64decode(c[0]["source"]["data"])
            return self.reply({"id": "msg_1", "type": "message", "role": "assistant", "model": j["model"], "stop_reason": "end_turn",
                               "content": [{"type": "thinking", "thinking": "", "signature": "x"},
                                           {"type": "text", "text": json.dumps({"problem": spag, "confidence": 0.9 if spag else 0.1, "reason": "лапша на столе" if spag else "деталь на месте"})}]})
        if j.get("serialNumber") != SN or j.get("checkCode") != CODE: return self.reply({"code": "3", "message": "Unauthorized"})
        if ep == "detail": return self.reply({"code": 0, "message": "Success", "detail": detail()})
        if ep == "_garble": state["garble"] = j.get("n", 0); return self.reply({"code": 0})
        if ep == "gcodeList" and state.get("garble", 0) > 0:      # битый список
            state["garble"] -= 1; b = b'{"code":0,"gcodeList":["x'; self.send_response(200); self.send_header("Content-Length", str(len(b))); self.end_headers(); self.wfile.write(b); return
        if ep == "gcodeList":
            return self.reply({"code": 0, "gcodeList": list(state["files"]), "gcodeListDetail": [
                {"gcodeFileName": n, "printingTime": 3600, "totalFilamentWeight": 12.5, "gcodeToolCnt": 1,
                 "gcodeToolDatas": [{"toolId": 0, "slotId": 1, "materialName": "PETG", "materialColor": "#7C1D2B", "filamentWeight": 12.5}]}
                for n in state["files"]]})
        if ep == "printGcode":
            if j.get("fileName") not in state["files"] or "levelingBeforePrint" not in j: return self.reply({"code": -1, "message": "bad request"})
            state["printed"], state["status"] = j["fileName"], "printing"; state["log"].append(("print", j))
            return self.reply({"code": 0, "message": "Success"})
        if ep == "control":
            p = j.get("payload", {}); a = p.get("args", {})
            if p.get("cmd") == "jobCtl_cmd":
                state["status"] = {"pause": "pause", "continue": "printing", "cancel": "cancel"}.get(a.get("action"), state["status"])
            if p.get("cmd") == "temperatureCtl_cmd":
                state["temps"] = a
            if p.get("cmd") == "printerCtl_cmd" and a.get("speed", -200) != -200: state["speed"] = a["speed"]
            if p.get("cmd") == "lightControl_cmd": state["light"] = a.get("status")
            return self.reply({"code": 0, "message": "Success"})      # как настоящая прошивка: «успех» на любую команду
        if ep == "_state": return self.reply({"code": 0, "temps": state.get("temps"), "status": state["status"], "printed": state["printed"], "log": state["log"],
                                              "sizes": {k: len(v) for k, v in state["files"].items()}})
        self.reply({"code": 404}, 404)

HTTPServer(("127.0.0.1", int(sys.argv[1])), H).serve_forever()

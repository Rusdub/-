import json,sys,os
m=sys.argv[1]; p=float(sys.argv[2]) if len(sys.argv)>2 else 0.55; n=int(sys.argv[3]) if len(sys.argv)>3 else 400
pr=m in('printing','pause')
d={"status":m,"printFileName":"vaza_zvezda.gcode" if pr or m=='error' else "","printProgress":p if pr else 0,"printDuration":9600 if pr else 0,"printLayer":int(n*p) if pr else 0,"targetPrintLayer":n if pr else 0,"errorCode":"E0112" if m=='error' else "","doorStatus":"close","lightStatus":"open","ipAddr":"192.168.1.45","firmwareVersion":"1.4.2",
"nozzleTemps":[231,29,134,29],"nozzleTargetTemps":[232 if pr else 0,0,135 if pr else 0,0],"platTemp":78,"platTargetTemp":80 if pr else 0,"chamberTemp":38,"chamberTargetTemp":0,"cameraStreamUrl":"http://10.0.2.2:8898/cam","printSpeedAdjust":100,
"matlStationInfo":{"slotCnt":4,"slotInfos":[{"slotId":1,"hasFilament":True,"materialName":"PETG","materialColor":"#2FA84F"},{"slotId":2,"hasFilament":True,"materialName":"PETG","materialColor":"#101010"},{"slotId":3,"hasFilament":True,"materialName":"PETG","materialColor":"#D8F5C8"},{"slotId":4,"hasFilament":True,"materialName":"PETG","materialColor":"#D1A24A"}]}}
json.dump(d,open(os.path.dirname(os.path.abspath(__file__))+'/state.json','w'))

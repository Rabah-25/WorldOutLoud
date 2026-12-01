export function detectionSource(source, language = 'en') {
  if (source === 'quest_yolov9t') return 'Quest YOLOv9t';
  if (source === 'backend_yolov9t') return language === 'fr' ? 'YOLOv9t serveur' : 'Server YOLOv9t';
  if (source === 'backend_yolo') return language === 'fr' ? 'YOLO serveur' : 'Server YOLO';
  if (source === 'gemini') return language === 'fr' ? 'Interprétation Gemini' : 'Gemini interpretation';
  return language === 'fr' ? 'Source non enregistrée' : 'Source not recorded';
}

// Webcam + MediaPipe hand tracking. detect() returns all 21 landmarks per hand
// (normalised, un-mirrored), or null when there is no new video frame.
import { FilesetResolver, HandLandmarker } from 'https://cdn.jsdelivr.net/npm/@mediapipe/tasks-vision@0.10.14/vision_bundle.mjs';

const WASM = 'https://cdn.jsdelivr.net/npm/@mediapipe/tasks-vision@0.10.14/wasm';
const MODEL = 'https://storage.googleapis.com/mediapipe-models/hand_landmarker/hand_landmarker/float16/1/hand_landmarker.task';
// MediaPipe labels handedness as if the image were mirrored; ours is not.
const FLIP_SIDE = { Left: 'Right', Right: 'Left' };

export async function startHands(video, onStatus) {
  onStatus('INITIALISING CAMERA');
  const stream = await navigator.mediaDevices.getUserMedia({
    video: { width: { ideal: 1280 }, height: { ideal: 720 }, facingMode: 'user' }, audio: false,
  });
  video.srcObject = stream;
  await video.play();

  onStatus('LOADING HAND MODEL');
  const fileset = await FilesetResolver.forVisionTasks(WASM);
  const landmarker = await HandLandmarker.createFromOptions(fileset, {
    baseOptions: { modelAssetPath: MODEL, delegate: 'GPU' },
    runningMode: 'VIDEO',
    numHands: 2,
    minHandDetectionConfidence: 0.5,
    minTrackingConfidence: 0.5,
  });

  let lastTime = -1;
  return function detect(now) {
    if (video.readyState < 2 || video.currentTime === lastTime) return null;
    lastTime = video.currentTime;
    try {
      const res = landmarker.detectForVideo(video, now);
      return res.landmarks.map((lm, i) => {
        const cat = res.handedness[i] && res.handedness[i][0];
        return { lm, side: cat ? FLIP_SIDE[cat.categoryName] || cat.categoryName : 'Hand', score: cat ? cat.score : 0 };
      });
    } catch (err) {
      console.error('[finger-slice] hand detection failed', err);
      return null;
    }
  };
}

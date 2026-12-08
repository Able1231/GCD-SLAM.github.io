const videoComparisonStates = new WeakMap();

function resizeAndPlay(video) {
  const canvas = document.getElementById(`${video.id}Merge`);
  if (!canvas) return;

  let state = videoComparisonStates.get(video);
  if (!state) {
    state = { position: 0.5, running: false };
    videoComparisonStates.set(video, state);

    const updatePosition = event => {
      const bounds = canvas.getBoundingClientRect();
      if (!bounds.width) return;
      state.position = Math.max(0, Math.min(1,
        (event.clientX - bounds.left) / bounds.width));
    };
    canvas.addEventListener('pointermove', updatePosition);
    canvas.addEventListener('pointerdown', updatePosition);
    video.addEventListener('play', () => drawComparison(video, canvas, state));
    video.addEventListener('pause', () => { state.running = false; });
    video.addEventListener('loadedmetadata', () => {
      sizeComparisonCanvas(video, canvas);
      drawComparison(video, canvas, state);
    });
    video.addEventListener('loadeddata', () => drawComparison(video, canvas, state));
  }

  video.style.display = 'none';
  if (video.videoWidth < 2 || !video.videoHeight) {
    video.play().then(() => {
      sizeComparisonCanvas(video, canvas);
      drawComparison(video, canvas, state);
    }).catch(() => {});
    return;
  }

  sizeComparisonCanvas(video, canvas);
  if (video.paused) {
    video.play().then(() => drawComparison(video, canvas, state)).catch(() => {});
  } else {
    drawComparison(video, canvas, state);
  }
}

function sizeComparisonCanvas(video, canvas) {
  const width = Math.floor(video.videoWidth / 2);
  if (width < 1 || video.videoHeight < 1) return;
  if (canvas.width !== width || canvas.height !== video.videoHeight) {
    canvas.width = width;
    canvas.height = video.videoHeight;
  }
}

function drawComparison(video, canvas, state) {
  if (state.running || video.paused || video.readyState < HTMLMediaElement.HAVE_CURRENT_DATA) return;
  state.running = true;
  const context = canvas.getContext('2d');
  const halfWidth = Math.floor(video.videoWidth / 2);
  const height = video.videoHeight;

  const draw = () => {
    if (video.paused || video.ended) {
      state.running = false;
      return;
    }
    const split = halfWidth * state.position;
    context.clearRect(0, 0, halfWidth, height);
    context.drawImage(video, 0, 0, halfWidth, height,
      0, 0, halfWidth, height);
    if (split < halfWidth) {
      context.drawImage(video, halfWidth + split, 0, halfWidth - split, height,
        split, 0, halfWidth - split, height);
    }

    const knobX = split;
    const knobY = Math.max(36, height * 0.1);
    context.beginPath();
    context.moveTo(knobX, 0);
    context.lineTo(knobX, height);
    context.strokeStyle = 'rgba(255,255,255,0.95)';
    context.lineWidth = Math.max(2, height * 0.006);
    context.stroke();

    context.beginPath();
    context.arc(knobX, knobY, Math.max(15, height * 0.035), 0, Math.PI * 2);
    context.fillStyle = 'rgba(20,20,20,0.62)';
    context.fill();
    context.strokeStyle = 'rgba(255,255,255,0.95)';
    context.lineWidth = Math.max(2, height * 0.004);
    context.stroke();
    context.beginPath();
    context.moveTo(knobX - height * 0.012, knobY);
    context.lineTo(knobX + height * 0.012, knobY);
    context.stroke();

    requestAnimationFrame(draw);
  };
  requestAnimationFrame(draw);
}

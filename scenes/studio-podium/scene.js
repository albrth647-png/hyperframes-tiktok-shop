      import * as THREE from './lib/three.module.js';

      const W = 1080;
      const H = 1920;
      const DURATION = 12;
      const FPS = 30;

      function mulberry32(seed) {
        let a = seed >>> 0;
        return function () {
          a |= 0;
          a = (a + 0x6d2b79f5) | 0;
          let t = Math.imul(a ^ (a >>> 15), 1 | a);
          t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t;
          return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
        };
      }

      function easeInOutSine(x) {
        return -(Math.cos(Math.PI * x) - 1) / 2;
      }

      function makeMarbleTexture() {
        const c = document.createElement('canvas');
        c.width = 512;
        c.height = 512;
        const ctx = c.getContext('2d');
        ctx.fillStyle = '#ece6dc';
        ctx.fillRect(0, 0, 512, 512);
        const rand = mulberry32(42);
        for (let i = 0; i < 30; i += 1) {
          ctx.beginPath();
          let x = rand() * 512;
          let y = rand() * 512;
          ctx.moveTo(x, y);
          for (let j = 0; j < 9; j += 1) {
            x += (rand() - 0.5) * 95;
            y += (rand() - 0.5) * 95;
            ctx.lineTo(x, y);
          }
          const r = Math.floor(120 + rand() * 45);
          const g = Math.floor(108 + rand() * 45);
          const b = Math.floor(95 + rand() * 45);
          ctx.strokeStyle = `rgba(${r},${g},${b},${0.08 + rand() * 0.14})`;
          ctx.lineWidth = 0.8 + rand() * 3.2;
          ctx.stroke();
        }
        const tex = new THREE.CanvasTexture(c);
        tex.wrapS = THREE.RepeatWrapping;
        tex.wrapT = THREE.RepeatWrapping;
        tex.colorSpace = THREE.SRGBColorSpace;
        return tex;
      }

      function makeRadialTexture(stops) {
        const c = document.createElement('canvas');
        c.width = 512;
        c.height = 512;
        const ctx = c.getContext('2d');
        const grad = ctx.createRadialGradient(256, 256, 0, 256, 256, 256);
        stops.forEach(([pos, color]) => grad.addColorStop(pos, color));
        ctx.fillStyle = grad;
        ctx.fillRect(0, 0, 512, 512);
        const tex = new THREE.CanvasTexture(c);
        tex.colorSpace = THREE.SRGBColorSpace;
        return tex;
      }

      const canvas = document.getElementById('scene');
      const renderer = new THREE.WebGLRenderer({ canvas, antialias: true, alpha: false, preserveDrawingBuffer: true });
      renderer.setPixelRatio(1);
      renderer.setSize(W, H, false);
      renderer.outputColorSpace = THREE.SRGBColorSpace;
      renderer.toneMapping = THREE.ACESFilmicToneMapping;
      renderer.toneMappingExposure = 1.15;
      renderer.shadowMap.enabled = true;
      renderer.shadowMap.type = THREE.PCFSoftShadowMap;

      const scene = new THREE.Scene();
      scene.background = new THREE.Color(0x05060a);
      scene.fog = new THREE.FogExp2(0x05060a, 0.045);

      const camera = new THREE.PerspectiveCamera(38, W / H, 0.1, 100);
      camera.position.set(0, 2.55, 9.6);
      camera.lookAt(0, 1.15, 0);

      // Backdrop glow
      const glowTex = makeRadialTexture([
        [0, 'rgba(255,214,170,0.55)'],
        [0.35, 'rgba(255,180,120,0.20)'],
        [0.7, 'rgba(40,30,40,0.10)'],
        [1, 'rgba(5,6,10,0)'],
      ]);
      const backdrop = new THREE.Mesh(
        new THREE.PlaneGeometry(18, 26),
        new THREE.MeshBasicMaterial({ map: glowTex, transparent: true, depthWrite: false })
      );
      backdrop.position.set(0, 4.2, -7);
      scene.add(backdrop);

      // Floor
      const floor = new THREE.Mesh(
        new THREE.CircleGeometry(14, 64),
        new THREE.MeshStandardMaterial({ color: 0x08080d, roughness: 0.32, metalness: 0.35 })
      );
      floor.rotation.x = -Math.PI / 2;
      floor.position.y = -1.1;
      floor.receiveShadow = true;
      scene.add(floor);

      const floorGlow = new THREE.Mesh(
        new THREE.PlaneGeometry(16, 16),
        new THREE.MeshBasicMaterial({
          map: makeRadialTexture([
            [0, 'rgba(255,205,150,0.32)'],
            [0.4, 'rgba(255,180,120,0.10)'],
            [1, 'rgba(0,0,0,0)'],
          ]),
          transparent: true,
          depthWrite: false,
          blending: THREE.AdditiveBlending,
        })
      );
      floorGlow.rotation.x = -Math.PI / 2;
      floorGlow.position.set(0, -1.09, 0.4);
      scene.add(floorGlow);

      // Podium
      const marble = makeMarbleTexture();
      const podium = new THREE.Mesh(
        new THREE.CylinderGeometry(2.35, 2.55, 1.1, 96),
        new THREE.MeshStandardMaterial({ map: marble, color: 0xffffff, roughness: 0.34, metalness: 0.06 })
      );
      podium.position.y = -0.55;
      podium.castShadow = true;
      podium.receiveShadow = true;
      scene.add(podium);

      const ring = new THREE.Mesh(
        new THREE.TorusGeometry(2.36, 0.035, 16, 96),
        new THREE.MeshStandardMaterial({ color: 0xd4af37, roughness: 0.25, metalness: 0.85 })
      );
      ring.rotation.x = Math.PI / 2;
      ring.position.y = 0.01;
      scene.add(ring);

      // Lights
      scene.add(new THREE.HemisphereLight(0xfff1dd, 0x0a0a12, 0.55));

      const key = new THREE.SpotLight(0xffd9a0, 120, 30, Math.PI / 5, 0.5, 1.2);
      key.position.set(-4, 7, 5);
      key.target.position.set(0, 0.2, 0);
      key.castShadow = true;
      key.shadow.mapSize.set(1024, 1024);
      key.shadow.bias = -0.0005;
      scene.add(key);
      scene.add(key.target);

      const rim = new THREE.SpotLight(0x9db8ff, 90, 30, Math.PI / 6, 0.6, 1.2);
      rim.position.set(5, 5, -4);
      rim.target.position.set(0, 0.8, 0);
      scene.add(rim);
      scene.add(rim.target);

      // Floating particles
      const PARTICLE_COUNT = 140;
      const rand = mulberry32(7);
      const base = new Float32Array(PARTICLE_COUNT * 3);
      const phase = new Float32Array(PARTICLE_COUNT);
      for (let i = 0; i < PARTICLE_COUNT; i += 1) {
        base[i * 3] = (rand() - 0.5) * 8;
        base[i * 3 + 1] = rand() * 6.5;
        base[i * 3 + 2] = (rand() - 0.5) * 6;
        phase[i] = rand() * Math.PI * 2;
      }
      const particleGeo = new THREE.BufferGeometry();
      const positions = new Float32Array(base);
      particleGeo.setAttribute('position', new THREE.BufferAttribute(positions, 3));
      const particles = new THREE.Points(
        particleGeo,
        new THREE.PointsMaterial({
          color: 0xffe2b8,
          size: 0.045,
          transparent: true,
          opacity: 0.55,
          depthWrite: false,
          blending: THREE.AdditiveBlending,
        })
      );
      scene.add(particles);

      function renderAt(t) {
        const time = Math.min(Math.max(t, 0), DURATION);
        const p = time / DURATION;
        const z = 9.6 - 1.35 * easeInOutSine(p);
        camera.position.set(-0.12 + 0.24 * p, 2.55 - 0.15 * p, z);
        camera.lookAt(0, 1.15, 0);

        key.position.x = -4 + 1.2 * easeInOutSine(p);
        key.intensity = 120 + 12 * Math.sin(p * Math.PI);

        for (let i = 0; i < PARTICLE_COUNT; i += 1) {
          const y = (base[i * 3 + 1] + time * 0.18) % 6.5;
          positions[i * 3] = base[i * 3] + Math.sin(time * 0.35 + phase[i]) * 0.16;
          positions[i * 3 + 1] = y + 0.2;
          positions[i * 3 + 2] = base[i * 3 + 2];
        }
        particleGeo.attributes.position.needsUpdate = true;

        renderer.render(scene, camera);
      }

      window.addEventListener('hf-seek', (e) => {
        renderAt(e.detail.time);
      });

      renderAt(0);
      window.__hf = window.__hf || {};
      window.__hf.buildReady = Promise.resolve();
      window.__studioScene = { duration: DURATION, fps: FPS, renderAt };

      const gsap = window.gsap;
      if (gsap) {
        const tl = gsap.timeline({ paused: true });
        tl.to('#scene', { opacity: 1, duration: DURATION, ease: 'none' }, 0);
        window.__timelines = window.__timelines || {};
        window.__timelines.main = tl;
      }

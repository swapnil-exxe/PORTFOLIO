import { Suspense, useMemo, useRef, useEffect, type MutableRefObject } from 'react'
import { useThree, useFrame } from '@react-three/fiber'
import { useGLTF } from '@react-three/drei'
import { EffectComposer, Bloom, DepthOfField, SMAA } from '@react-three/postprocessing'
import * as THREE from 'three'
import Env from './Env'
import { FOCUS_POINTS, FRAMES_PER_NODE } from '../data/focusPoints'

const MODEL_URL = `${import.meta.env.BASE_URL}models/me.glb`
useGLTF.preload(MODEL_URL)

const POINTS = FOCUS_POINTS as readonly string[]
const M = POINTS.length
const RESUME_FRAMES = M * FRAMES_PER_NODE
const WORKS_ENTRANCE = 50
const FPS = 24
const NODE_LINE = 0.3

function GradientBackground() {
  const top = '#6f8572'
  const bottom = '#b8b39a'
  const steep = 1.35

  const uniforms = useMemo(
    () => ({
      uTop: { value: new THREE.Color() },
      uBottom: { value: new THREE.Color() },
      uSteep: { value: 1 },
    }),
    []
  )
  uniforms.uTop.value.set(top)
  uniforms.uBottom.value.set(bottom)
  uniforms.uSteep.value = steep

  return (
    <mesh scale={100}>
      <sphereGeometry args={[1, 32, 32]} />
      <shaderMaterial
        side={THREE.BackSide}
        depthWrite={false}
        uniforms={uniforms}
        vertexShader={/* glsl */ `
          varying vec3 vDir;
          void main() {
            vDir = normalize(position);
            gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.0);
          }
        `}
        fragmentShader={/* glsl */ `
          uniform vec3 uTop;
          uniform vec3 uBottom;
          uniform float uSteep;
          varying vec3 vDir;
          void main() {
            float t = clamp(vDir.y * uSteep * 0.5 + 0.5, 0.0, 1.0);
            gl_FragColor = vec4(mix(uBottom, uTop, t), 1.0);
          }
        `}
      />
    </mesh>
  )
}

function Lights() {
  return (
    <>
      <Env
        intensity={0.65}
        rotationX={0}
        rotationY={0}
        rotationZ={0}
        asBackground={false}
        bgIntensity={0.3}
        bgBlur={0}
      />
      <hemisphereLight args={['#f6f4ef', '#383d46', 0.85]} />
      <directionalLight
        position={[4, 7, 5]}
        intensity={1.65}
        color="#ffe2ca"
        castShadow
        shadow-mapSize={[1024, 1024]}
      />
      <directionalLight position={[-5, 4, -3]} intensity={1.35} color="#9fc6ff" />
    </>
  )
}

function CharacterRig({
  focusRef,
  frameRef,
}: {
  focusRef: MutableRefObject<THREE.Vector3>
  frameRef: MutableRefObject<number>
}) {
  const gltf: any = useGLTF(MODEL_URL)
  const scene = useMemo(() => gltf.scene.clone(true) as THREE.Group, [gltf.scene])

  const cam = {
    damping: 0.1,
    dwell: 0.35,
    parallax: 3.5,
    parallaxEase: 0.1,
    mobilePullback: 1.22,
    mobileTimelineShift: 0.12,
  }

  const eyeCfg = {
    defaultX: -0.75, // Strong sideways default gaze matching reference
    defaultY: 0.12,
    maxYaw: 20,
    maxPitch: 10,
    ease: 0.08,
  }

  const { get } = useThree()
  const mouse = useRef({ x: eyeCfg.defaultX, y: eyeCfg.defaultY })
  const smouse = useRef({ x: 0, y: 0 })
  const eyeMouse = useRef({ x: eyeCfg.defaultX, y: eyeCfg.defaultY })
  const hasPointer = useRef(false)
  const reducedMotion = useRef(false)
  const isTouch = useRef(false)
  const isMobile = useRef(typeof window !== 'undefined' ? window.innerWidth <= 768 : false)
  const nextBlinkAt = useRef(2.8)

  useEffect(() => {
    isTouch.current = window.matchMedia('(pointer: coarse)').matches
    const mq = window.matchMedia('(prefers-reduced-motion: reduce)')
    reducedMotion.current = mq.matches
    const onMq = (e: MediaQueryListEvent) => {
      reducedMotion.current = e.matches
    }
    mq.addEventListener('change', onMq)

    const onMove = (e: PointerEvent) => {
      if (e.pointerType !== 'mouse' || reducedMotion.current) return
      hasPointer.current = true
      mouse.current.x = (e.clientX / window.innerWidth) * 2 - 1
      mouse.current.y = -(e.clientY / window.innerHeight) * 2 + 1
    }
    const onLeave = () => {
      hasPointer.current = false
      mouse.current.x = eyeCfg.defaultX
      mouse.current.y = eyeCfg.defaultY
    }
    const onResize = () => {
      isMobile.current = window.innerWidth <= 768
    }
    window.addEventListener('pointermove', onMove, { passive: true })
    document.addEventListener('mouseleave', onLeave)
    window.addEventListener('resize', onResize, { passive: true })
    return () => {
      mq.removeEventListener('change', onMq)
      window.removeEventListener('pointermove', onMove)
      document.removeEventListener('mouseleave', onLeave)
      window.removeEventListener('resize', onResize)
    }
  }, [eyeCfg.defaultX, eyeCfg.defaultY])

  const { mixer, actions, totalFrames, glbCam, startPoint, points, focusNode, eyes, head, lidL, lidR, browL, browR, bust } =
    useMemo(() => {
      let camObj: THREE.Object3D | null = null
      let startPt: THREE.Object3D | null = null
      let worksPt: THREE.Object3D | null = null
      const pts: (THREE.Object3D | null)[] = POINTS.map(() => null)
      const eyeObjs: { obj: THREE.Object3D; baseRot: THREE.Euler }[] = []
      let headObj: THREE.Object3D | null = null
      let lL: THREE.Object3D | null = null
      let lR: THREE.Object3D | null = null
      let bL: THREE.Object3D | null = null
      let bR: THREE.Object3D | null = null
      let bustObj: THREE.Object3D | null = null

      scene.traverse((o: any) => {
        if (o.isMesh) {
          o.castShadow = true
          o.receiveShadow = true
        }
        const nm = o.name || ''
        if (o.isCamera || nm === 'Camera') camObj = o
        if (nm === 'focus-start' || nm === 'focus-0') startPt = o
        if (nm === 'focus-works') worksPt = o
        const pi = POINTS.indexOf(nm)
        if (pi !== -1) pts[pi] = o
        if (nm.toLowerCase().includes('eye') && !nm.toLowerCase().includes('eyelid') && !nm.toLowerCase().includes('eyebrow')) {
          eyeObjs.push({ obj: o, baseRot: o.rotation.clone() })
        }
        if (nm === 'head_group') headObj = o
        if (nm === 'eyelid_L') lL = o
        if (nm === 'eyelid_R') lR = o
        if (nm === 'eyebrow_L') bL = o
        if (nm === 'eyebrow_R') bR = o
        if (nm === 'swapnil_bust') bustObj = o
      })

      const mx = new THREE.AnimationMixer(scene)
      const clips: THREE.AnimationClip[] = gltf.animations || []
      const acts = clips.map((c) => {
        const a = mx.clipAction(c)
        a.play()
        a.paused = true
        return { action: a, duration: c.duration }
      })
      const camClip = clips.find((c) => c.name === 'CameraAction') || clips[0]
      const tf = camClip ? Math.round(camClip.duration * FPS) : RESUME_FRAMES + WORKS_ENTRANCE

      return {
        mixer: mx,
        actions: acts,
        totalFrames: tf,
        glbCam: camObj as THREE.Object3D | null,
        startPoint: startPt as THREE.Object3D | null,
        points: pts,
        focusNode: (worksPt || pts[pts.length - 1]) as THREE.Object3D | null,
        eyes: eyeObjs,
        head: headObj as THREE.Object3D | null,
        lidL: lL as THREE.Object3D | null,
        lidR: lR as THREE.Object3D | null,
        browL: bL as THREE.Object3D | null,
        browR: bR as THREE.Object3D | null,
        bust: bustObj as THREE.Object3D | null,
      }
    }, [scene, gltf.animations])

  const tlEls = useRef<(HTMLElement | null)[] | null>(null)
  const galleryEl = useRef<HTMLElement | null>(null)
  const frameSmooth = useRef(0)

  const posA = useRef(new THREE.Vector3())
  const posB = useRef(new THREE.Vector3())
  const camPos = useRef(new THREE.Vector3())
  const camQuat = useRef(new THREE.Quaternion())
  const camScl = useRef(new THREE.Vector3())
  const tmpVec = useRef(new THREE.Vector3())
  const paraEuler = useRef(new THREE.Euler(0, 0, 0, 'YXZ'))
  const paraQuat = useRef(new THREE.Quaternion())

  useFrame((state, delta) => {
    const dt = Math.min(delta, 0.1)
    const elapsed = state.clock.elapsedTime
    const a = reducedMotion.current ? 1 : 1 - Math.pow(cam.damping, dt)

    if (!tlEls.current || tlEls.current.some((el) => el && !el.isConnected)) {
      tlEls.current = POINTS.map((p) => document.querySelector<HTMLElement>(`.tl-entry[data-point="${p}"]`))
    }

    const dwell = (t: number) => {
      const d = cam.dwell * 0.5
      if (d <= 0) return t
      const u = THREE.MathUtils.clamp((t - d) / (1 - 2 * d), 0, 1)
      return u * u * (3 - 2 * u)
    }

    let sTarget = -1
    if (M > 0 && tlEls.current.every(Boolean)) {
      const tops = tlEls.current.map((el) => el!.getBoundingClientRect().top + window.scrollY)
      const refLine = window.scrollY + window.innerHeight * NODE_LINE
      if (refLine <= tops[0]) {
        const heroScroll = Math.max(1, tops[0] - window.innerHeight * NODE_LINE)
        sTarget = -1 + dwell(THREE.MathUtils.clamp(window.scrollY / heroScroll, 0, 1))
      } else if (refLine >= tops[M - 1]) {
        sTarget = M - 1
      } else {
        for (let i = 0; i < M - 1; i++) {
          if (refLine <= tops[i + 1]) {
            const t = (refLine - tops[i]) / Math.max(1, tops[i + 1] - tops[i])
            sTarget = i + dwell(t)
            break
          }
        }
      }
    }

    let frameTarget = THREE.MathUtils.clamp((sTarget + 1) * FRAMES_PER_NODE, 0, RESUME_FRAMES)
    let inWorks = false
    if (!galleryEl.current) galleryEl.current = document.querySelector('.wk-gallery')
    if (galleryEl.current) {
      const ih = window.innerHeight
      const rectTop = galleryEl.current.getBoundingClientRect().top
      const range = Math.max(0, galleryEl.current.offsetHeight - ih)
      if (rectTop < ih) {
        inWorks = true
        const entranceEnd = Math.min(RESUME_FRAMES + WORKS_ENTRANCE, totalFrames)
        if (rectTop > 0) {
          const pA = THREE.MathUtils.clamp(1 - rectTop / ih, 0, 1)
          frameTarget = RESUME_FRAMES + (entranceEnd - RESUME_FRAMES) * pA
        } else {
          const scrolled = THREE.MathUtils.clamp(-rectTop, 0, range)
          const pB = THREE.MathUtils.clamp(scrolled / Math.max(1, window.innerWidth), 0, 1)
          frameTarget = entranceEnd + (totalFrames - entranceEnd) * pB
        }
      }
    }

    const smoothOff = THREE.MathUtils.smoothstep(frameTarget, RESUME_FRAMES, RESUME_FRAMES + WORKS_ENTRANCE)
    const aEff = reducedMotion.current ? 1 : THREE.MathUtils.lerp(a, 1, smoothOff)
    frameSmooth.current += (frameTarget - frameSmooth.current) * aEff
    const frame = frameSmooth.current
    frameRef.current = frame

    if (actions.length) {
      const t = frame / FPS
      for (const { action: act, duration } of actions) {
        act.time = Math.min(t, duration)
      }
      mixer.update(0)
    }

    const s = THREE.MathUtils.clamp(frame / FRAMES_PER_NODE - 1, -1, M - 1)

    if (inWorks && focusNode) {
      focusNode.getWorldPosition(focusRef.current)
    } else if (s < 0 && startPoint && points[0]) {
      startPoint.getWorldPosition(posA.current)
      points[0].getWorldPosition(posB.current)
      focusRef.current.lerpVectors(posA.current, posB.current, THREE.MathUtils.clamp(s + 1, 0, 1))
    } else {
      const sc = THREE.MathUtils.clamp(s, 0, M - 1)
      const iA = Math.floor(sc)
      const iB = Math.min(iA + 1, M - 1)
      const f = sc - iA
      if (points[iA] && points[iB]) {
        points[iA]!.getWorldPosition(posA.current)
        points[iB]!.getWorldPosition(posB.current)
        focusRef.current.lerpVectors(posA.current, posB.current, f)
      }
    }

    // Touch-device gentle idle gaze (preserves sideways default when idle)
    if (!reducedMotion.current && isTouch.current && !hasPointer.current) {
      mouse.current.x = eyeCfg.defaultX + Math.sin(elapsed * 0.5) * 0.2
      mouse.current.y = eyeCfg.defaultY + Math.cos(elapsed * 0.4) * 0.08
    }

    const ee = reducedMotion.current ? 1 : 1 - Math.pow(eyeCfg.ease, dt)
    eyeMouse.current.x += (mouse.current.x - eyeMouse.current.x) * ee
    eyeMouse.current.y += (mouse.current.y - eyeMouse.current.y) * ee

    const yaw = THREE.MathUtils.degToRad(
      THREE.MathUtils.clamp(eyeMouse.current.x * eyeCfg.maxYaw, -eyeCfg.maxYaw, eyeCfg.maxYaw)
    )
    const pitch = THREE.MathUtils.degToRad(
      THREE.MathUtils.clamp(-eyeMouse.current.y * eyeCfg.maxPitch, -eyeCfg.maxPitch, eyeCfg.maxPitch)
    )

    for (const { obj, baseRot } of eyes) {
      obj.rotation.set(baseRot.x + pitch, baseRot.y + yaw, baseRot.z)
    }

    if (browL && browR) {
      const lift = reducedMotion.current ? 0 : eyeMouse.current.y * 0.01
      browL.position.y = 0.195 + lift
      browR.position.y = 0.195 + lift * 0.85
    }

    if (lidL && lidR) {
      let blinkScale = 0.22
      if (!reducedMotion.current && elapsed >= nextBlinkAt.current) {
        const dtBlink = elapsed - nextBlinkAt.current
        const blinkDur = 0.15
        if (dtBlink < blinkDur) {
          blinkScale = 0.22 + Math.sin((dtBlink / blinkDur) * Math.PI) * 0.95
        } else {
          nextBlinkAt.current = elapsed + 2.8 + (elapsed % 2.0)
        }
      }
      lidL.scale.y = blinkScale
      lidR.scale.y = blinkScale
    }

    if (!reducedMotion.current) {
      if (bust) bust.position.y = Math.sin(elapsed * 1.35) * 0.01
      if (head) {
        head.rotation.set(
          pitch * 0.18 + Math.sin(elapsed * 0.75) * 0.012,
          yaw * 0.22,
          Math.sin(elapsed * 0.55) * 0.015
        )
      }
    }

    const camera = get().camera
    if (glbCam && camera instanceof THREE.PerspectiveCamera) {
      glbCam.updateWorldMatrix(true, false)
      glbCam.matrixWorld.decompose(camPos.current, camQuat.current, camScl.current)

      const me = reducedMotion.current ? 1 : 1 - Math.pow(cam.parallaxEase, dt)
      const targetParallaxX = hasPointer.current ? mouse.current.x : 0
      const targetParallaxY = hasPointer.current ? mouse.current.y : 0
      smouse.current.x += (targetParallaxX - smouse.current.x) * me
      smouse.current.y += (targetParallaxY - smouse.current.y) * me

      const ax = reducedMotion.current ? 0 : THREE.MathUtils.degToRad(cam.parallax)
      paraEuler.current.set(-smouse.current.y * ax, -smouse.current.x * ax, 0)
      paraQuat.current.setFromEuler(paraEuler.current)

      tmpVec.current.copy(camPos.current).sub(focusRef.current).applyQuaternion(paraQuat.current)
      if (isMobile.current) tmpVec.current.multiplyScalar(cam.mobilePullback)
      tmpVec.current.add(focusRef.current)

      camera.position.copy(tmpVec.current)
      camera.quaternion.multiplyQuaternions(paraQuat.current, camQuat.current)

      if (isMobile.current && cam.mobileTimelineShift !== 0) {
        const tlWeight = THREE.MathUtils.smoothstep(s, -0.8, 0.3) * (1 - smoothOff)
        if (tlWeight > 0) {
          const dist = camera.position.distanceTo(focusRef.current)
          camera.translateX(-dist * cam.mobileTimelineShift * tlWeight)
        }
      }
      camera.updateMatrixWorld()
    }
  })

  return <primitive object={scene} />
}

function PostEffects({ focusRef }: { focusRef: MutableRefObject<THREE.Vector3> }) {
  const dofRef = useRef<any>(null)
  const { camera } = useThree()

  useFrame(() => {
    if (!dofRef.current) return
    dofRef.current.target = focusRef.current
    const dist = camera.position.distanceTo(focusRef.current)
    dofRef.current.cocMaterial.uniforms.focusDistance.value = dist
  })

  return (
    <EffectComposer multisampling={0}>
      <DepthOfField ref={dofRef} focusDistance={0} focalLength={0.025} bokehScale={0.5} />
      <Bloom intensity={0.08} luminanceThreshold={0.92} luminanceSmoothing={0.4} mipmapBlur />
      <SMAA />
    </EffectComposer>
  )
}

export default function Scene() {
  const focusRef = useRef(new THREE.Vector3(0, 0.72, 0))
  const frameRef = useRef(0)

  return (
    <>
      <GradientBackground />
      <Lights />
      <Suspense fallback={null}>
        <CharacterRig focusRef={focusRef} frameRef={frameRef} />
      </Suspense>
      <PostEffects focusRef={focusRef} />
    </>
  )
}

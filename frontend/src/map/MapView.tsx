import { useEffect, useRef, useState } from 'react'
import maplibregl, { type GeoJSONSource, type Map as MLMap, type MapMouseEvent } from 'maplibre-gl'
import { TerraDraw, TerraDrawLineStringMode, TerraDrawPointMode } from 'terra-draw'
import { TerraDrawMapLibreGLAdapter } from 'terra-draw-maplibre-gl-adapter'
import 'maplibre-gl/dist/maplibre-gl.css'
import type { Feature, FeatureCollection } from 'geojson'
import { useAppStore, hasCrosswalkGostIssue, hasTrafficLightIssue } from '../store'
import type { Crosswalk, Road, TrafficLight } from '../api/types'

const EMPTY: FeatureCollection = { type: 'FeatureCollection', features: [] }

const DEFAULT_CENTER: [number, number] = (() => {
  const raw = import.meta.env.VITE_MAP_CENTER
  if (raw) {
    const [lon, lat] = raw.split(',').map(Number)
    if (!Number.isNaN(lon) && !Number.isNaN(lat)) return [lon, lat]
  }
  return [60.830724, 56.907319]
})()

const DEFAULT_ZOOM = Number(import.meta.env.VITE_MAP_ZOOM) || 12

const CROSSWALK_ICON_URL = '/icons/crosswalk.png'
const TRAFFIC_LIGHT_ICON_URL = '/icons/traffic-light.png'

function preloadIcon(url: string): Promise<HTMLImageElement | null> {
  return new Promise((resolve) => {
    const img = new Image()
    img.onload = () => resolve(img)
    img.onerror = () => resolve(null)
    img.src = url
  })
}

const roadsFC = (roads: Road[]): FeatureCollection => ({
  type: 'FeatureCollection',
  features: roads.map((r) => {
    const { geometry, ...props } = r
    return { type: 'Feature', id: r.id, properties: props, geometry } as Feature
  }),
})

const crosswalksFC = (items: Crosswalk[]): FeatureCollection => ({
  type: 'FeatureCollection',
  features: items.map((c) => {
    const { geometry, ...props } = c
    return {
      type: 'Feature',
      id: c.id,
      properties: { ...props, regulated: c.is_regulated ? 'yes' : 'no' },
      geometry,
    } as Feature
  }),
})

const trafficLightsFC = (items: TrafficLight[]): FeatureCollection => ({
  type: 'FeatureCollection',
  features: items.map((t) => {
    const { geometry, ...props } = t
    return { type: 'Feature', id: t.id, properties: props, geometry } as Feature
  }),
})

function addSourcesAndLayers(
  map: MLMap,
  hasCrosswalkIcon: boolean,
  hasTrafficLightIcon: boolean,
) {
  map.addSource('roads', { type: 'geojson', data: EMPTY })
  map.addSource('crosswalks', { type: 'geojson', data: EMPTY })
  map.addSource('traffic-lights', { type: 'geojson', data: EMPTY })

  map.addLayer({
    id: 'roads',
    type: 'line',
    source: 'roads',
    layout: { 'line-cap': 'round', 'line-join': 'round' },
    paint: {
      'line-color': '#2563eb',
      'line-width': ['interpolate', ['linear'], ['zoom'], 8, 1.5, 14, 5, 18, 9] as any,
      'line-opacity': 0.85,
    },
  })

  map.addLayer({
    id: 'roads-selected',
    type: 'line',
    source: 'roads',
    filter: ['==', ['get', 'id'], '__none__'] as any,
    layout: { 'line-cap': 'round', 'line-join': 'round' },
    paint: { 'line-color': '#f97316', 'line-width': 8, 'line-opacity': 0.9 },
  })

  if (hasCrosswalkIcon) {
    map.addLayer({
      id: 'crosswalks',
      type: 'symbol',
      source: 'crosswalks',
      layout: {
        'icon-image': 'crosswalk-icon',
        'icon-size': 1,
        'icon-allow-overlap': true,
        'icon-ignore-placement': true,
      } as any,
      paint: { 'icon-opacity': 1 },
    })
  } else {
    map.addLayer({
      id: 'crosswalks',
      type: 'circle',
      source: 'crosswalks',
      paint: {
        'circle-radius': ['interpolate', ['linear'], ['zoom'], 10, 5, 16, 9] as any,
        'circle-color': [
          'match',
          ['get', 'regulated'],
          'yes',
          '#16a34a',
          'no',
          '#dc2626',
          '#6b7280',
        ] as any,
        'circle-stroke-color': '#ffffff',
        'circle-stroke-width': 2,
      },
    })
  }

  if (hasTrafficLightIcon) {
    map.addLayer({
      id: 'traffic-lights',
      type: 'symbol',
      source: 'traffic-lights',
      layout: {
        'icon-image': 'traffic-light-icon',
        'icon-size': 1,
        'icon-allow-overlap': true,
        'icon-ignore-placement': true,
      } as any,
      paint: { 'icon-opacity': 1 },
    })
  } else {
    map.addLayer({
      id: 'traffic-lights',
      type: 'circle',
      source: 'traffic-lights',
      paint: {
        'circle-radius': ['interpolate', ['linear'], ['zoom'], 10, 5, 16, 9] as any,
        'circle-color': '#7c3aed',
        'circle-stroke-color': '#ffffff',
        'circle-stroke-width': 2,
      },
    })
  }

  map.addLayer({
    id: 'crosswalks-selected',
    type: 'symbol',
    source: 'crosswalks',
    filter: ['==', ['get', 'id'], '__none__'] as any,
    layout: {
      'icon-image': 'crosswalk-icon',
      'icon-size': 1.5,
      'icon-allow-overlap': true,
      'icon-ignore-placement': true,
      'icon-halo-color': '#111827',
      'icon-halo-width': 3,
    } as any,
    paint: { 'icon-opacity': 1 },
  })

  map.addLayer({
    id: 'traffic-lights-selected',
    type: 'symbol',
    source: 'traffic-lights',
    filter: ['==', ['get', 'id'], '__none__'] as any,
    layout: {
      'icon-image': 'traffic-light-icon',
      'icon-size': 1.5,
      'icon-allow-overlap': true,
      'icon-ignore-placement': true,
      'icon-halo-color': '#111827',
      'icon-halo-width': 3,
    } as any,
    paint: { 'icon-opacity': 1 },
  })
}

export default function MapView() {
  const containerRef = useRef<HTMLDivElement>(null)
  const mapRef = useRef<MLMap | null>(null)
  const drawRef = useRef<TerraDraw | null>(null)
  const [ready, setReady] = useState(false)

  const roads = useAppStore((s) => s.roads)
  const crosswalks = useAppStore((s) => s.crosswalks)
  const trafficLights = useAppStore((s) => s.trafficLights)
  const selection = useAppStore((s) => s.selection)
  const drawMode = useAppStore((s) => s.drawMode)
  const onlyGostIssues = useAppStore((s) => s.onlyGostIssues)
  const flyToTarget = useAppStore((s) => s.flyToTarget)
  const setFlyToTarget = useAppStore((s) => s.setFlyToTarget)

  const showRoads = useAppStore((s) => s.showRoads)
  const showCrosswalks = useAppStore((s) => s.showCrosswalks)
  const showTrafficLights = useAppStore((s) => s.showTrafficLights)
  const setShowRoads = useAppStore((s) => s.setShowRoads)
  const setShowCrosswalks = useAppStore((s) => s.setShowCrosswalks)
  const setShowTrafficLights = useAppStore((s) => s.setShowTrafficLights)

  // 1. Инициализация карты
  useEffect(() => {
    if (!containerRef.current) return

    const map = new maplibregl.Map({
      container: containerRef.current,
      style: {
        version: 8,
        sources: {
          osm: {
            type: 'raster',
            tiles: [['https:/', 'tile.openstreetmap.org', '{z}', '{x}', '{y}.png'].join('/')],
            tileSize: 256,
            attribution: '© OpenStreetMap contributors',
          },
        },
        layers: [
          {
            id: 'background',
            type: 'background',
            paint: { 'background-color': '#eef2f6' },
          },
          { id: 'osm', type: 'raster', source: 'osm' },
        ],
      },
      center: DEFAULT_CENTER,
      zoom: DEFAULT_ZOOM,
      attributionControl: { compact: true },
    })

    map.addControl(new maplibregl.NavigationControl({ showCompass: false }), 'top-left')
    map.addControl(new maplibregl.ScaleControl({ unit: 'metric' }), 'bottom-left')

    map.on('load', async () => {
      const [crosswalkImg, trafficLightImg] = await Promise.all([
        preloadIcon(CROSSWALK_ICON_URL),
        preloadIcon(TRAFFIC_LIGHT_ICON_URL),
      ])

      if (crosswalkImg) map.addImage('crosswalk-icon', crosswalkImg)
      if (trafficLightImg) map.addImage('traffic-light-icon', trafficLightImg)

      addSourcesAndLayers(map, !!crosswalkImg, !!trafficLightImg)
      setReady(true)
    })

    mapRef.current = map
    return () => {
      map.remove()
      mapRef.current = null
      setReady(false)
    }
  }, [])

  // 2. Клики и курсор
  useEffect(() => {
    const map = mapRef.current
    if (!map) return

    const hit = (e: MapMouseEvent, layer: string) => {
      if (!map.getLayer(layer)) return undefined
      return map.queryRenderedFeatures(e.point, { layers: [layer] })[0]
    }

    const onClick = (e: MapMouseEvent) => {
      const st = useAppStore.getState()
      if (st.drawMode !== 'idle' || st.pending) return

      const cw = hit(e, 'crosswalks')
      if (cw?.properties?.id) return st.select({ kind: 'crosswalk', id: cw.properties.id })

      const tl = hit(e, 'traffic-lights')
      if (tl?.properties?.id) return st.select({ kind: 'traffic_light', id: tl.properties.id })

      const rd = hit(e, 'roads')
      if (rd?.properties?.id) return st.select({ kind: 'road', id: rd.properties.id })

      st.select(null)
    }

    const onMove = (e: MapMouseEvent) => {
      const st = useAppStore.getState()
      if (st.drawMode !== 'idle') {
        map.getCanvas().style.cursor = 'crosshair'
        return
      }
      const any =
        hit(e, 'crosswalks') || hit(e, 'traffic-lights') || hit(e, 'roads') ? true : false
      map.getCanvas().style.cursor = any ? 'pointer' : ''
    }

    map.on('click', onClick)
    map.on('mousemove', onMove)
    return () => {
      map.off('click', onClick)
      map.off('mousemove', onMove)
    }
  }, [])

  // 3. Синхронизация данных в источники с учётом видимости слоёв и фильтра ГОСТ
  useEffect(() => {
    const map = mapRef.current
    if (!map || !ready) return

    const set = (id: string, data: FeatureCollection) => {
      const src = map.getSource(id) as GeoJSONSource | undefined
      src?.setData(data)
    }

    const visibleRoads = showRoads ? roads : []
    const visibleCrosswalks = !showCrosswalks
      ? []
      : onlyGostIssues
        ? crosswalks.filter((c) => hasCrosswalkGostIssue(c))
        : crosswalks
    const visibleLights = !showTrafficLights
      ? []
      : onlyGostIssues
        ? trafficLights.filter((t) => hasTrafficLightIssue(t))
        : trafficLights

    set('roads', roadsFC(visibleRoads))
    set('crosswalks', crosswalksFC(visibleCrosswalks))
    set('traffic-lights', trafficLightsFC(visibleLights))
  }, [
    ready,
    roads,
    crosswalks,
    trafficLights,
    onlyGostIssues,
    showRoads,
    showCrosswalks,
    showTrafficLights,
  ])

  // 4. Перелёт карты на цель поиска
  useEffect(() => {
    const map = mapRef.current
    if (!map || !ready || !flyToTarget) return
    const { lon, lat, zoom = 17 } = flyToTarget
    map.flyTo({ center: [lon, lat], zoom, duration: 1200 })
    setFlyToTarget(null)
  }, [ready, flyToTarget, setFlyToTarget])

  // 5. Подсветка выбранного объекта
  useEffect(() => {
    const map = mapRef.current
    if (!map || !ready) return
    const roadId = selection?.kind === 'road' ? selection.id : 'none'
    const cwId = selection?.kind === 'crosswalk' ? selection.id : 'none'
    const tlId = selection?.kind === 'traffic_light' ? selection.id : 'none'
    map.setFilter('roads-selected', ['==', ['get', 'id'], roadId] as any)
    map.setFilter('crosswalks-selected', ['==', ['get', 'id'], cwId] as any)
    map.setFilter('traffic-lights-selected', ['==', ['get', 'id'], tlId] as any)
  }, [ready, selection])

  // 6. Terra Draw
  useEffect(() => {
    const map = mapRef.current
    if (!map || !ready || drawRef.current) return
    const draw = new TerraDraw({
      adapter: new TerraDrawMapLibreGLAdapter({ map, coordinatePrecision: 9 }),
      modes: [new TerraDrawLineStringMode(), new TerraDrawPointMode()],
    })
    draw.start()
    draw.setMode('static')
    draw.on('finish', (id) => {
      const snapshot = draw.getSnapshot()
      const featureId = typeof id === 'object' && id !== null && 'id' in id ? (id as any).id : id
      const feature =
        snapshot.find((f) => String(f.id) === String(featureId)) ?? snapshot[snapshot.length - 1]
      const st = useAppStore.getState()
      const mode = st.drawMode
      setTimeout(() => {
        draw.clear()
        draw.setMode('static')
      }, 0)
      st.setDrawMode('idle')
      if (!feature) return
      if (mode === 'road' && feature.geometry.type === 'LineString') {
        st.setPending({ kind: 'road', geometry: feature.geometry })
      } else if (mode === 'crosswalk' && feature.geometry.type === 'Point') {
        st.setPending({ kind: 'crosswalk', geometry: feature.geometry })
      } else if (mode === 'traffic_light' && feature.geometry.type === 'Point') {
        st.setPending({ kind: 'traffic_light', geometry: feature.geometry })
      }
    })
    drawRef.current = draw
    return () => {
      try {
        draw.stop()
      } catch {
        /* noop */
      }
      drawRef.current = null
    }
  }, [ready])

  // 7. Переключение режима рисования
  useEffect(() => {
    const map = mapRef.current
    const draw = drawRef.current
    if (!map || !draw) return
    if (drawMode === 'road') {
      draw.setMode('linestring')
      map.doubleClickZoom.disable()
    } else if (drawMode === 'crosswalk' || drawMode === 'traffic_light') {
      draw.setMode('point')
      map.doubleClickZoom.disable()
    } else {
      draw.setMode('static')
      map.doubleClickZoom.enable()
    }
  }, [drawMode, ready])

  return (
    <>
      <div ref={containerRef} className="map" />
       <div className="map-layers-panel">
        <label className="map-layer-toggle">
          <input
            type="checkbox"
            checked={showRoads}
            onChange={(e) => setShowRoads(e.target.checked)}
          />
          <span className="dot road" />
          Дороги
        </label>
        <label className="map-layer-toggle">
          <input
            type="checkbox"
            checked={showCrosswalks}
            onChange={(e) => setShowCrosswalks(e.target.checked)}
          />
          <img src={CROSSWALK_ICON_URL} alt="" className="map-layer-icon" />
          Переходы
        </label>
        <label className="map-layer-toggle">
          <input
            type="checkbox"
            checked={showTrafficLights}
            onChange={(e) => setShowTrafficLights(e.target.checked)}
          />
          <img src={TRAFFIC_LIGHT_ICON_URL} alt="" className="map-layer-icon" />
          Светофоры
        </label>
      </div>
    </>
  )
}
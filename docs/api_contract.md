# API contract

All responses are JSON unless an export endpoint is requested. `data_mode` is `empty`, `demo`, or `processed`.

- `GET /api/health`: `{status:string,data_mode:string,db:{connected:boolean,postgis:boolean},last_pipeline_run:null|{id,status,started_at,completed_at,details},version:string}`
- `GET /api/aoi`: GeoJSON `FeatureCollection`
- `GET /api/dashboard?from=&to=`: `{data_mode,as_of:null|string,mangrove:{area_ha:null|number,delta_ha:null|number,delta_days:null|number,quality:null|number},channels:{reference_segments:null|number,mean_width_m:null|number,disconnected_segments:null|number},alerts:{high,review,low,needs_review},trend:[{date,mangrove_area_ha,quality_score,tide_level_m,usable}],comparison_pairs:[{from,to,tide_diff_m:null|number,compatible:boolean,reason_if_not:null|string}],limitations:string[]}`
- `GET /api/scenes?processed=&usable=&page=&page_size=`: `{data_mode,items:[{scene_id,date_utc,aoi_cloud_pct,nodata_pct,tide_level_m,tide_source,tide_status,usable,processed,quality_score}],total}`
- `GET /api/scenes/{id}`: one scene object or `404`
- `GET /api/map/layers?date=`: `{date,bounds,layers:[{id,kind, label,url,available}]}`
- `GET /api/compare?from=&to=`: `{data_mode,from,to,tide_diff_m,compatible,reason_if_not,changes:FeatureCollection,stats}`
- `GET /api/changes?type=&persistent=&from=&to=`: `{data_mode}` plus GeoJSON `FeatureCollection`; features have `{type,area_ha,first_observed,last_observed,observations_count,persistent,confidence,confidence_components}`
- `GET /api/alerts?priority=&status=&q=&from=&to=&page=&page_size=`: `{data_mode,items,total,page,page_size}`
- `GET /api/alerts/{id}`: alert object plus `evidence,timeline:[{date,event}],confidence_breakdown,notes`
- `PATCH /api/alerts/{id}`: `{status}` -> updated alert; write authorization required.
- `POST /api/alerts/{id}/notes`: `{text,author}` -> created note; write authorization required.
- `GET /api/export?what=scenes|alerts|changes&format=csv|geojson`: downloaded CSV or GeoJSON.
- `GET /api/export/report.pdf?alert_id=`: `application/pdf`
- `GET /api/evaluation`: `{mapping_results:{available,generated_at,data},tide_validation:{available,generated_at,data},changes_eval:{available,generated_at,data}}`
- `POST /api/experimental/analysis`: experimental-only GeoTIFF comparison response; never writes DB or dashboard data.

# Tennis Match Predictor API

FastAPI сервис для предсказания результатов теннисных матчей с использованием логистической регрессии.

## Запуск с Docker

```bash
docker-compose up --build
```

API будет доступен на http://localhost:8000

## Пример запроса /forward

### Bash / Linux / Mac
```bash
curl -X POST http://localhost:8000/forward \
  -H "Content-Type: application/json" \
  -d '{
    "atp_point_diff": 1090.0,
    "atp_rank_diff": -6.0,
    "age_diff": 12.0,
    "height_diff": 3.0,
    "best_of": 3,
    "draw_size": 32,
    "h2h_diff": 0.0,
    "h2h_surface_diff": 0.0,
    "diff_n_games": 0.0,
    "elo_diff": 150.0,
    "elo_surface_diff": 120.0,
    "elo_grad_5_diff": 10.0,
    "elo_grad_10_diff": 8.0,
    "elo_grad_20_diff": 5.0,
    "elo_grad_35_diff": 3.0,
    "elo_grad_50_diff": 2.0,
    "elo_grad_100_diff": 1.0,
    "elo_grad_250_diff": 0.5,
    "p_1stin_last_2000_diff": 2.0,
    "p_1stwon_last_2000_diff": 3.0,
    "p_2ndwon_last_2000_diff": 1.5,
    "p_ace_last_2000_diff": 2.0,
    "p_bpsaved_last_2000_diff": 1.0,
    "p_df_last_2000_diff": -0.5,
    "p_svgms_last_2000_diff": 1.0,
    "p_win_last_2000_diff": 5.0
  }'
```

### PowerShell / Windows
```powershell
Invoke-RestMethod -Uri "http://localhost:8000/forward" -Method POST -ContentType "application/json" -Body '{"atp_point_diff":1090.0,"atp_rank_diff":-6.0,"age_diff":12.0,"height_diff":3.0,"best_of":3,"draw_size":32,"h2h_diff":0.0,"h2h_surface_diff":0.0,"diff_n_games":0.0,"elo_diff":150.0,"elo_surface_diff":120.0,"elo_grad_5_diff":10.0,"elo_grad_10_diff":8.0,"elo_grad_20_diff":5.0,"elo_grad_35_diff":3.0,"elo_grad_50_diff":2.0,"elo_grad_100_diff":1.0,"elo_grad_250_diff":0.5,"p_1stin_last_2000_diff":2.0,"p_1stwon_last_2000_diff":3.0,"p_2ndwon_last_2000_diff":1.5,"p_ace_last_2000_diff":2.0,"p_bpsaved_last_2000_diff":1.0,"p_df_last_2000_diff":-0.5,"p_svgms_last_2000_diff":1.0,"p_win_last_2000_diff":5.0}'
```

## Документация

- Swagger UI: http://localhost:8000/docs


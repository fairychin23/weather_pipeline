CREATE TABLE IF NOT EXISTS weather_daily (
    city text NOT NULL,
    date date NOT NULL,
    temp_max_c numeric (4, 1),
    temp_min_c numeric (4, 1),
    precip_mm numeric (5, 1),
    loaded_at timestamptz NOT NULL
DEFAULT now (),
    PRIMARY KEY (city, date)
);
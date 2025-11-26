module.exports = {
  apps: [
    {
      name: "admin_dashboard_backend",
      script: "/root/admin_dashboard/.venv/bin/uvicorn",
      args: "trunk:xlite --host 0.0.0.0 --port 8005",
      interpreter: "none",
      watch: false,
      autorestart: true,
      env: {
        PYTHONUNBUFFERED: "1",
        DATABASE_URL: "postgresql://admindashboard:admin@localhost/admindashboard",
        SECRET_KEY: "supersecretkey",
        JWT_ALGORITHM: "HS256",
        ACCESS_TOKEN_EXPIRE_MINUTES: "60",
        INGESTION_KEY: "arealsecretkey"
      },
      log_date_format: "YYYY-MM-DD HH:mm Z",
      error_file: "/root/admin_dashboard/logs/err.log",
      out_file: "/root/admin_dashboard/logs/out.log",
      merge_logs: true
    }
  ]
};

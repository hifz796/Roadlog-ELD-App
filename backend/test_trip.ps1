# Fill in a username/password for an account you've already created (driver or admin)
$username = "YOUR_USERNAME_HERE"
$password = "YOUR_PASSWORD_HERE"

$loginBody = @{ username = $username; password = $password } | ConvertTo-Json
$login = Invoke-RestMethod -Uri "http://localhost:8000/api/auth/login/" -Method Post -Body $loginBody -ContentType "application/json"
$token = $login.access
Write-Host "Logged in OK, token acquired." -ForegroundColor Green

$tripBody = @{
    current_location       = "Richmond, VA"
    pickup_location         = "Baltimore, MD"
    dropoff_location        = "Newark, NJ"
    current_cycle_used_hrs  = 10
} | ConvertTo-Json

try {
    $resp = Invoke-RestMethod -Uri "http://localhost:8000/api/trips/" -Method Post `
        -Body $tripBody -ContentType "application/json" `
        -Headers @{ Authorization = "Bearer $token" }
    Write-Host "SUCCESS:" -ForegroundColor Green
    $resp | ConvertTo-Json -Depth 10
}
catch {
    Write-Host "TRIP CREATION FAILED:" -ForegroundColor Red
    $_.ErrorDetails.Message
}

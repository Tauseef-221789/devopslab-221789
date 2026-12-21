<?php

declare(strict_types=1);

namespace Tests;

use App\Application;
use App\Config;
use App\Http\Request;
use PDO;
use PHPUnit\Framework\TestCase;

final class AuthTest extends TestCase
{
    private string $dir;
    private string $dbPath;

    protected function setUp(): void
    {
        $this->dir = sys_get_temp_dir() . '/auth-test-' . bin2hex(random_bytes(6));
        mkdir($this->dir);
        $this->dbPath = $this->dir . '/users.sqlite';
    }

    protected function tearDown(): void
    {
        $files = glob($this->dir . '/*');
        foreach ($files === false ? [] : $files as $file) {
            unlink($file);
        }
        rmdir($this->dir);
    }

    private function app(?string $dbPath = null): Application
    {
        return new Application(new Config(
            __DIR__ . '/../../dataset/flight_delay_results.csv',
            ['http://localhost:4200'],
            '1.2.3',
            $dbPath ?? $this->dbPath,
        ));
    }

    /**
     * @param array<string, string> $headers
     * @return array{status: int, headers: array<string, string>, data: array<string, mixed>}
     */
    private function call(string $method, string $path, string $body = '', array $headers = [], ?Application $app = null): array
    {
        $response = ($app ?? $this->app())->handle(new Request($method, $path, [], $headers, $body));
        $data = json_decode($response->body, true);

        return ['status' => $response->status, 'headers' => $response->headers, 'data' => is_array($data) ? $data : []];
    }

    /**
     * @param array<string, mixed> $payload
     * @return array{status: int, headers: array<string, string>, data: array<string, mixed>}
     */
    private function post(string $path, array $payload): array
    {
        return $this->call('POST', $path, json_encode($payload, JSON_THROW_ON_ERROR));
    }

    /** @return array{status: int, headers: array<string, string>, data: array<string, mixed>} */
    private function register(string $email = 'ada@example.com', string $password = 'correct horse'): array
    {
        return $this->post('/api/auth/register', ['name' => 'Ada Lovelace', 'email' => $email, 'password' => $password]);
    }

    /** @param array<string, mixed> $data */
    private function tokenOf(array $data): string
    {
        self::assertIsString($data['token']);

        return $data['token'];
    }

    /** @return array<string, string> */
    private function bearer(string $token): array
    {
        return ['authorization' => 'Bearer ' . $token];
    }

    public function testRegisterReturnsUserAndToken(): void
    {
        $r = $this->register('  Ada@Example.COM ');

        self::assertSame(201, $r['status']);
        self::assertSame('success', $r['data']['status']);
        self::assertSame(['id' => 1, 'name' => 'Ada Lovelace', 'email' => 'ada@example.com'], $r['data']['user']);
        self::assertMatchesRegularExpression('/^[0-9a-f]{64}$/', $this->tokenOf($r['data']));
        self::assertArrayNotHasKey('password', $r['data']['user']);
    }

    public function testDuplicateEmailIsRejectedCaseInsensitively(): void
    {
        $this->register('ada@example.com');
        $r = $this->register('ADA@example.com');

        self::assertSame(409, $r['status']);
        self::assertSame(['status' => 'error', 'message' => 'An account with this email already exists.'], $r['data']);
    }

    public function testRegisterValidationErrors(): void
    {
        $r = $this->post('/api/auth/register', ['name' => '   ', 'email' => 'not-an-email', 'password' => 'short']);

        self::assertSame(422, $r['status']);
        self::assertSame('Validation failed.', $r['data']['message']);
        self::assertIsArray($r['data']['errors']);
        self::assertSame(['name', 'email', 'password'], array_keys($r['data']['errors']));
    }

    public function testRegisterLengthLimits(): void
    {
        $r = $this->post('/api/auth/register', [
            'name' => str_repeat('n', 81),
            'email' => str_repeat('a', 185) . '@x.com',
            'password' => str_repeat('p', 201),
        ]);

        self::assertSame(422, $r['status']);
        self::assertIsArray($r['data']['errors']);
        self::assertSame(['name', 'email', 'password'], array_keys($r['data']['errors']));

        $edge = $this->post('/api/auth/register', ['name' => str_repeat('n', 80), 'email' => 'edge@example.com', 'password' => str_repeat('p', 200)]);
        self::assertSame(201, $edge['status']);
    }

    public function testRegisterRejectsNonObjectAndWrongTypes(): void
    {
        foreach (['not json', '[1,2]', '"str"', ''] as $body) {
            $r = $this->call('POST', '/api/auth/register', $body);
            self::assertSame(422, $r['status'], $body);
            self::assertSame('Validation failed.', $r['data']['message']);
        }

        $typed = $this->post('/api/auth/register', ['name' => 5, 'email' => ['a'], 'password' => true]);
        self::assertSame(422, $typed['status']);
        self::assertIsArray($typed['data']['errors']);
        self::assertCount(3, $typed['data']['errors']);
    }

    public function testLoginSucceedsWithNewToken(): void
    {
        $registered = $this->register();
        $r = $this->post('/api/auth/login', ['email' => 'ADA@example.com ', 'password' => 'correct horse']);

        self::assertSame(200, $r['status']);
        self::assertSame($registered['data']['user'], $r['data']['user']);
        self::assertNotSame($this->tokenOf($registered['data']), $this->tokenOf($r['data']));
    }

    public function testLoginRejectsWrongPasswordAndUnknownEmail(): void
    {
        $this->register();
        $expected = ['status' => 'error', 'message' => 'Invalid email or password.'];

        $wrong = $this->post('/api/auth/login', ['email' => 'ada@example.com', 'password' => 'wrong password']);
        $unknown = $this->post('/api/auth/login', ['email' => 'nobody@example.com', 'password' => 'correct horse']);

        self::assertSame(401, $wrong['status']);
        self::assertSame($expected, $wrong['data']);
        self::assertSame(401, $unknown['status']);
        self::assertSame($expected, $unknown['data']);
    }

    public function testLoginMissingFieldsIs422(): void
    {
        $r = $this->post('/api/auth/login', ['email' => 'ada@example.com']);

        self::assertSame(422, $r['status']);
        self::assertIsArray($r['data']['errors']);
        self::assertSame(['password'], array_keys($r['data']['errors']));
        self::assertSame(422, $this->call('POST', '/api/auth/login', '[]')['status']);
    }

    public function testMeWithValidToken(): void
    {
        $token = $this->tokenOf($this->register()['data']);
        $r = $this->call('GET', '/api/auth/me', '', $this->bearer($token));

        self::assertSame(200, $r['status']);
        self::assertSame(['status' => 'success', 'user' => ['id' => 1, 'name' => 'Ada Lovelace', 'email' => 'ada@example.com']], $r['data']);
    }

    public function testMeWithoutOrInvalidToken(): void
    {
        $this->register();
        $expected = ['status' => 'error', 'message' => 'Not signed in.'];

        self::assertSame(['status' => 401, 'data' => $expected], $this->subset($this->call('GET', '/api/auth/me')));
        self::assertSame(401, $this->call('GET', '/api/auth/me', '', $this->bearer(str_repeat('0', 64)))['status']);
        self::assertSame(401, $this->call('GET', '/api/auth/me', '', ['authorization' => 'Basic abc'])['status']);
        self::assertSame(401, $this->call('GET', '/api/auth/me', '', ['authorization' => 'Bearer '])['status']);
    }

    public function testExpiredTokenIsRejected(): void
    {
        $token = $this->tokenOf($this->register()['data']);
        $pdo = new PDO('sqlite:' . $this->dbPath);
        $pdo->exec('UPDATE sessions SET expires_at = ' . (time() - 1));

        $r = $this->call('GET', '/api/auth/me', '', $this->bearer($token));
        self::assertSame(401, $r['status']);
        self::assertSame('Not signed in.', $r['data']['message']);
    }

    public function testLogoutRevokesToken(): void
    {
        $token = $this->tokenOf($this->register()['data']);
        $other = $this->tokenOf($this->post('/api/auth/login', ['email' => 'ada@example.com', 'password' => 'correct horse'])['data']);

        $out = $this->call('POST', '/api/auth/logout', '', $this->bearer($token));
        self::assertSame(200, $out['status']);
        self::assertSame(['status' => 'success', 'message' => 'Signed out.'], $out['data']);

        self::assertSame(401, $this->call('GET', '/api/auth/me', '', $this->bearer($token))['status']);
        self::assertSame(401, $this->call('POST', '/api/auth/logout', '', $this->bearer($token))['status']);
        self::assertSame(200, $this->call('GET', '/api/auth/me', '', $this->bearer($other))['status'], 'other sessions stay valid');
    }

    public function testLogoutWithoutTokenIs401(): void
    {
        $r = $this->call('POST', '/api/auth/logout');

        self::assertSame(401, $r['status']);
        self::assertSame(['status' => 'error', 'message' => 'Not signed in.'], $r['data']);
    }

    public function testOnlyHashesAreStored(): void
    {
        $r = $this->register();
        $token = $this->tokenOf($r['data']);
        $pdo = new PDO('sqlite:' . $this->dbPath);

        $stmt = $pdo->prepare('SELECT token_hash FROM sessions');
        $stmt->execute();
        self::assertSame(hash('sha256', $token), $stmt->fetchColumn());
        $stmt = $pdo->prepare('SELECT password_hash FROM users');
        $stmt->execute();
        $hash = $stmt->fetchColumn();
        self::assertIsString($hash);
        self::assertTrue(password_verify('correct horse', $hash));
    }

    public function testAuthRoutesRejectWrongMethods(): void
    {
        self::assertSame(405, $this->call('GET', '/api/auth/register')['status']);
        self::assertSame(405, $this->call('GET', '/api/auth/login')['status']);
        self::assertSame(405, $this->call('POST', '/api/auth/me')['status']);
        self::assertSame(405, $this->call('GET', '/api/auth/logout')['status']);
    }

    public function testCorsPreflightAllowsAuthorizationHeader(): void
    {
        $r = $this->call('OPTIONS', '/api/auth/me', '', [
            'origin' => 'http://localhost:4200',
            'access-control-request-method' => 'GET',
            'access-control-request-headers' => 'authorization',
        ]);

        self::assertSame(204, $r['status']);
        self::assertSame('Content-Type, Accept, Authorization', $r['headers']['Access-Control-Allow-Headers']);
        self::assertSame('GET, POST, OPTIONS', $r['headers']['Access-Control-Allow-Methods']);
        self::assertSame('http://localhost:4200', $r['headers']['Access-Control-Allow-Origin']);
    }

    public function testUnavailableDatabaseReturns503ForAuthOnly(): void
    {
        $app = $this->app('/proc/no-such-dir/users.sqlite');

        $r = $this->call('POST', '/api/auth/login', '{"email":"a@b.co","password":"password1"}', [], $app);
        self::assertSame(503, $r['status']);
        self::assertSame(['status' => 'error', 'message' => 'Accounts are unavailable.'], $r['data']);

        self::assertSame(200, $this->call('GET', '/api/results', '', [], $app)['status']);
    }

    /**
     * @param array{status: int, headers: array<string, string>, data: array<string, mixed>} $r
     * @return array{status: int, data: array<string, mixed>}
     */
    private function subset(array $r): array
    {
        return ['status' => $r['status'], 'data' => $r['data']];
    }
}

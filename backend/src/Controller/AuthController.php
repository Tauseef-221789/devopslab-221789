<?php

declare(strict_types=1);

namespace App\Controller;

use App\Http\Request;
use App\Http\Response;
use App\Repository\UserRepository;

/** Registration, login and bearer-token sessions. Tokens are random; only their sha256 is stored. */
final class AuthController
{
    /** A valid bcrypt hash of a throwaway string, verified when the email is unknown so timing stays similar. */
    private const DUMMY_HASH = '$2y$10$Wg5.MXsi.nnXSp1MN4a0hu5DxN8lPJOwNtfcc51TSDZUh2hbupRUW';

    private const NO_STORE = ['Cache-Control' => 'no-store'];

    public function __construct(private readonly UserRepository $users)
    {
    }

    public function register(Request $request): Response
    {
        $body = $request->json() ?? [];
        $errors = [];

        $name = $body['name'] ?? null;
        $name = is_string($name) ? trim($name) : null;
        if ($name === null || $name === '') {
            $errors['name'] = 'Name is required.';
        } elseif (self::length($name) > 80) {
            $errors['name'] = 'Name must be at most 80 characters.';
        }

        $email = $body['email'] ?? null;
        $email = is_string($email) ? strtolower(trim($email)) : null;
        if ($email === null || $email === '') {
            $errors['email'] = 'Email is required.';
        } elseif (strlen($email) > 190) {
            $errors['email'] = 'Email must be at most 190 characters.';
        } elseif (filter_var($email, FILTER_VALIDATE_EMAIL) === false) {
            $errors['email'] = 'Enter a valid email address.';
        }

        $password = $body['password'] ?? null;
        if (!is_string($password) || $password === '') {
            $errors['password'] = 'Password is required.';
        } elseif (self::length($password) < 8) {
            $errors['password'] = 'Password must be at least 8 characters.';
        } elseif (self::length($password) > 200) {
            $errors['password'] = 'Password must be at most 200 characters.';
        }

        if ($errors !== [] || $name === null || $email === null || !is_string($password)) {
            return self::validationFailed($errors);
        }

        $id = $this->users->create($name, $email, password_hash($password, PASSWORD_DEFAULT));
        if ($id === null) {
            return Response::json(['status' => 'error', 'message' => 'An account with this email already exists.'], 409, self::NO_STORE);
        }

        return $this->signedIn(['id' => $id, 'name' => $name, 'email' => $email], 201);
    }

    public function login(Request $request): Response
    {
        $body = $request->json() ?? [];
        $errors = [];

        $email = $body['email'] ?? null;
        $email = is_string($email) ? strtolower(trim($email)) : '';
        if ($email === '') {
            $errors['email'] = 'Email is required.';
        }

        $password = $body['password'] ?? null;
        if (!is_string($password) || $password === '') {
            $errors['password'] = 'Password is required.';
        }

        if ($errors !== [] || !is_string($password)) {
            return self::validationFailed($errors);
        }

        $user = $this->users->findByEmail($email);
        $valid = password_verify($password, $user['password_hash'] ?? self::DUMMY_HASH);
        if ($user === null || !$valid) {
            return Response::json(['status' => 'error', 'message' => 'Invalid email or password.'], 401, self::NO_STORE);
        }

        return $this->signedIn(['id' => $user['id'], 'name' => $user['name'], 'email' => $user['email']], 200);
    }

    public function me(Request $request): Response
    {
        $token = self::bearer($request);
        $user = $token === null ? null : $this->users->findByTokenHash(self::hash($token));
        if ($user === null) {
            return self::notSignedIn();
        }

        return Response::json(['status' => 'success', 'user' => $user], 200, self::NO_STORE);
    }

    public function logout(Request $request): Response
    {
        $token = self::bearer($request);
        $hash = $token === null ? null : self::hash($token);
        if ($hash === null || $this->users->findByTokenHash($hash) === null) {
            return self::notSignedIn();
        }
        $this->users->deleteSession($hash);

        return Response::json(['status' => 'success', 'message' => 'Signed out.'], 200, self::NO_STORE);
    }

    /** @param array{id: int, name: string, email: string} $user */
    private function signedIn(array $user, int $status): Response
    {
        $token = bin2hex(random_bytes(32));
        $this->users->createSession($user['id'], self::hash($token));

        return Response::json(['status' => 'success', 'user' => $user, 'token' => $token], $status, self::NO_STORE);
    }

    /** @param array<string, string> $errors */
    private static function validationFailed(array $errors): Response
    {
        return Response::json(['status' => 'error', 'message' => 'Validation failed.', 'errors' => $errors], 422, self::NO_STORE);
    }

    private static function notSignedIn(): Response
    {
        return Response::json(['status' => 'error', 'message' => 'Not signed in.'], 401, self::NO_STORE);
    }

    private static function bearer(Request $request): ?string
    {
        $header = $request->header('Authorization');
        if ($header !== null && preg_match('/^Bearer +([A-Za-z0-9]{1,128})$/i', trim($header), $m) === 1) {
            return $m[1];
        }

        return null;
    }

    private static function hash(string $token): string
    {
        return hash('sha256', $token);
    }

    /** Length in characters (not bytes); falls back to bytes for invalid UTF-8. */
    private static function length(string $value): int
    {
        $count = preg_match_all('/./su', $value);

        return $count === false ? strlen($value) : $count;
    }
}

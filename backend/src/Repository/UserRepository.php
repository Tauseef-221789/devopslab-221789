<?php

declare(strict_types=1);

namespace App\Repository;

use PDO;
use PDOException;

/**
 * Accounts and sessions in a SQLite file. The connection is opened (and the schema created)
 * on first use; a PDOException from here means "accounts are unavailable".
 */
final class UserRepository
{
    public const SESSION_TTL = 7 * 86400;

    private ?PDO $pdo = null;

    public function __construct(private readonly string $path)
    {
    }

    /** @return int|null the new user id, or null when the email is already registered */
    public function create(string $name, string $email, string $passwordHash, ?int $now = null): ?int
    {
        $pdo = $this->pdo();
        try {
            $stmt = $pdo->prepare('INSERT INTO users (name, email, password_hash, created_at) VALUES (:name, :email, :hash, :created)');
            $stmt->execute(['name' => $name, 'email' => $email, 'hash' => $passwordHash, 'created' => $now ?? time()]);
        } catch (PDOException $e) {
            if ($e->getCode() === '23000') {
                return null;
            }
            throw $e;
        }

        return (int) $pdo->lastInsertId();
    }

    /** @return array{id: int, name: string, email: string, password_hash: string}|null */
    public function findByEmail(string $email): ?array
    {
        $stmt = $this->pdo()->prepare('SELECT id, name, email, password_hash FROM users WHERE email = :email');
        $stmt->execute(['email' => $email]);
        $row = $stmt->fetch(PDO::FETCH_ASSOC);

        return is_array($row) ? [
            'id' => (int) $row['id'],
            'name' => (string) $row['name'],
            'email' => (string) $row['email'],
            'password_hash' => (string) $row['password_hash'],
        ] : null;
    }

    /** Stores a session for the sha256 of a bearer token and drops this user's expired sessions. */
    public function createSession(int $userId, string $tokenHash, ?int $now = null): void
    {
        $now ??= time();
        $pdo = $this->pdo();
        $pdo->prepare('DELETE FROM sessions WHERE user_id = :user AND expires_at <= :now')
            ->execute(['user' => $userId, 'now' => $now]);
        $pdo->prepare('INSERT INTO sessions (token_hash, user_id, created_at, expires_at) VALUES (:hash, :user, :created, :expires)')
            ->execute(['hash' => $tokenHash, 'user' => $userId, 'created' => $now, 'expires' => $now + self::SESSION_TTL]);
    }

    /** @return array{id: int, name: string, email: string}|null */
    public function findByTokenHash(string $tokenHash, ?int $now = null): ?array
    {
        $stmt = $this->pdo()->prepare(
            'SELECT u.id, u.name, u.email FROM sessions s JOIN users u ON u.id = s.user_id '
            . 'WHERE s.token_hash = :hash AND s.expires_at > :now',
        );
        $stmt->execute(['hash' => $tokenHash, 'now' => $now ?? time()]);
        $row = $stmt->fetch(PDO::FETCH_ASSOC);

        return is_array($row) ? ['id' => (int) $row['id'], 'name' => (string) $row['name'], 'email' => (string) $row['email']] : null;
    }

    public function deleteSession(string $tokenHash): void
    {
        $this->pdo()->prepare('DELETE FROM sessions WHERE token_hash = :hash')->execute(['hash' => $tokenHash]);
    }

    private function pdo(): PDO
    {
        if ($this->pdo !== null) {
            return $this->pdo;
        }

        $dir = dirname($this->path);
        if (!is_dir($dir) && !@mkdir($dir, 0775, true) && !is_dir($dir)) {
            throw new PDOException('Cannot create the accounts directory.');
        }

        $pdo = new PDO('sqlite:' . $this->path, null, null, [
            PDO::ATTR_ERRMODE => PDO::ERRMODE_EXCEPTION,
            PDO::ATTR_DEFAULT_FETCH_MODE => PDO::FETCH_ASSOC,
        ]);
        $pdo->exec('PRAGMA busy_timeout = 5000');
        $pdo->exec('PRAGMA foreign_keys = ON');
        $pdo->exec(
            'CREATE TABLE IF NOT EXISTS users ('
            . 'id INTEGER PRIMARY KEY AUTOINCREMENT, name TEXT NOT NULL, email TEXT NOT NULL UNIQUE, '
            . 'password_hash TEXT NOT NULL, created_at INTEGER NOT NULL)',
        );
        $pdo->exec(
            'CREATE TABLE IF NOT EXISTS sessions ('
            . 'token_hash TEXT NOT NULL UNIQUE, user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE, '
            . 'created_at INTEGER NOT NULL, expires_at INTEGER NOT NULL)',
        );

        return $this->pdo = $pdo;
    }
}

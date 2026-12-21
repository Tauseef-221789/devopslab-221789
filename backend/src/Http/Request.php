<?php

declare(strict_types=1);

namespace App\Http;

final class Request
{
    /**
     * @param array<string, string> $query
     * @param array<string, string> $headers lower-cased header names
     */
    public function __construct(
        public readonly string $method,
        public readonly string $path,
        public readonly array $query = [],
        public readonly array $headers = [],
        public readonly string $body = '',
    ) {
    }

    public static function fromGlobals(): self
    {
        $uri = $_SERVER['REQUEST_URI'] ?? '/';
        $uri = is_string($uri) ? $uri : '/';
        $path = parse_url($uri, PHP_URL_PATH);
        $path = is_string($path) && $path !== '' ? $path : '/';
        $path = $path === '/' ? '/' : rtrim($path, '/');

        $headers = [];
        foreach ($_SERVER as $key => $value) {
            if (is_string($value) && str_starts_with($key, 'HTTP_')) {
                $headers[strtolower(str_replace('_', '-', substr($key, 5)))] = $value;
            }
        }
        // Apache hands the header over as HTTP_AUTHORIZATION (via SetEnvIf) or, after an
        // internal redirect such as FallbackResource, as REDIRECT_HTTP_AUTHORIZATION.
        if (!isset($headers['authorization'])) {
            $redirected = $_SERVER['REDIRECT_HTTP_AUTHORIZATION'] ?? null;
            if (is_string($redirected) && $redirected !== '') {
                $headers['authorization'] = $redirected;
            }
        }
        if (isset($_SERVER['CONTENT_TYPE']) && is_string($_SERVER['CONTENT_TYPE'])) {
            $headers['content-type'] = $_SERVER['CONTENT_TYPE'];
        }

        /** @var array<string, string> $query */
        $query = array_filter($_GET, 'is_string');

        $method = $_SERVER['REQUEST_METHOD'] ?? 'GET';

        return new self(
            strtoupper(is_string($method) ? $method : 'GET'),
            $path,
            $query,
            $headers,
            (string) file_get_contents('php://input'),
        );
    }

    public function header(string $name): ?string
    {
        return $this->headers[strtolower($name)] ?? null;
    }

    /** @return array<int|string, mixed>|null decoded JSON object, or null when the body is not a JSON object */
    public function json(): ?array
    {
        $decoded = json_decode($this->body, true);

        return is_array($decoded) && !array_is_list($decoded) ? $decoded : null;
    }
}

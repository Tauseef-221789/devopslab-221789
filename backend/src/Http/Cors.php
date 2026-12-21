<?php

declare(strict_types=1);

namespace App\Http;

/**
 * Cross-Origin Resource Sharing for the browser frontend.
 * The Angular app is served from a different origin (another port or host) than this API,
 * so browsers only expose responses when the matching Access-Control-* headers are present.
 */
final class Cors
{
    private const METHODS = 'GET, POST, OPTIONS';
    public const HEADERS = 'Content-Type, Accept, Authorization';

    /** @param list<string> $allowedOrigins */
    public function __construct(private readonly array $allowedOrigins)
    {
    }

    public function isPreflight(Request $request): bool
    {
        return $request->method === 'OPTIONS' && $request->header('Access-Control-Request-Method') !== null;
    }

    public function preflight(Request $request): Response
    {
        return $this->decorate($request, new Response(204));
    }

    public function decorate(Request $request, Response $response): Response
    {
        $origin = $request->header('Origin');
        // Responses differ per Origin, so shared caches must key on it.
        $response = $response->withHeader('Vary', 'Origin');
        if ($origin === null || !$this->isAllowed($origin)) {
            return $response;
        }

        $response = $response
            ->withHeader('Access-Control-Allow-Origin', in_array('*', $this->allowedOrigins, true) ? '*' : $origin);

        if ($this->isPreflight($request)) {
            $response = $response
                ->withHeader('Access-Control-Allow-Methods', self::METHODS)
                ->withHeader('Access-Control-Allow-Headers', self::HEADERS)
                ->withHeader('Access-Control-Max-Age', '600');
        }

        return $response;
    }

    private function isAllowed(string $origin): bool
    {
        return in_array('*', $this->allowedOrigins, true) || in_array($origin, $this->allowedOrigins, true);
    }
}

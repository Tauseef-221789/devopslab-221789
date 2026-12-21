<?php

declare(strict_types=1);

namespace App;

use App\Controller\ApiController;
use App\Controller\AuthController;
use App\Http\Cors;
use App\Http\Request;
use App\Http\Response;
use App\Repository\ResultsRepository;
use App\Repository\UserRepository;
use PDOException;
use RuntimeException;

/** Front controller: routing, CORS and uniform JSON error handling. */
final class Application
{
    private readonly ApiController $api;
    private readonly AuthController $auth;
    private readonly Cors $cors;

    public function __construct(Config $config)
    {
        $this->api = new ApiController(new ResultsRepository($config->datasetPath), $config);
        // The SQLite file is only opened on the first auth request, so the results API never depends on it.
        $this->auth = new AuthController(new UserRepository($config->usersDbPath));
        $this->cors = new Cors($config->allowedOrigins);
    }

    public function handle(Request $request): Response
    {
        if ($this->cors->isPreflight($request)) {
            return $this->cors->preflight($request);
        }

        try {
            $response = $this->dispatch($request);
        } catch (PDOException) {
            $response = Response::json(['status' => 'error', 'message' => 'Accounts are unavailable.'], 503);
        } catch (RuntimeException) {
            $response = Response::json(['status' => 'error', 'message' => 'The benchmark dataset could not be read.'], 500);
        }

        return $this->cors->decorate($request, $response);
    }

    private function dispatch(Request $request): Response
    {
        $routes = [
            '/' => ['GET' => $this->api->home(...)],
            '/api/health' => ['GET' => $this->api->health(...)],
            '/api/hello' => ['GET' => $this->api->hello(...)],
            '/api/results' => ['GET' => $this->api->results(...)],
            '/api/summary' => ['GET' => $this->api->summary(...)],
            '/api/model-status' => ['GET' => $this->api->modelStatus(...)],
            '/api/predict/staged' => ['POST' => $this->api->predictStaged(...)],
            '/api/auth/register' => ['POST' => $this->auth->register(...)],
            '/api/auth/login' => ['POST' => $this->auth->login(...)],
            '/api/auth/me' => ['GET' => $this->auth->me(...)],
            '/api/auth/logout' => ['POST' => $this->auth->logout(...)],
        ];

        if (!isset($routes[$request->path])) {
            return Response::json(['status' => 'error', 'message' => 'Route not found.'], 404);
        }

        $method = $request->method === 'HEAD' ? 'GET' : $request->method;
        $handler = $routes[$request->path][$method] ?? null;
        if ($handler === null) {
            return Response::json(['status' => 'error', 'message' => 'Method not allowed.'], 405, [
                'Allow' => implode(', ', array_keys($routes[$request->path])),
            ]);
        }

        return $handler($request);
    }
}

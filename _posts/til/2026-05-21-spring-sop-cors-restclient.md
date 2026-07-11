---
layout: post
title: "SOP / CORS"
date: 2026-05-21 00:00:00 +0900
permalink: /blog/spring-sop-cors-restclient/
tags: ["spring", "backend"]
source_path: "spring/sop-cors-restclient.md"
last_modified_at: 2026-05-21
math: true
---

## SOP (Same Origin Policy, 동일 출처 정책)

**JavaScript(Ajax)에서 현재 페이지와 다른 Origin으로는 요청을 보낼 수 없다**는 브라우저 보안 정책.<br>

Origin = **프로토콜 + 도메인 + 포트** 가 모두 같아야 Same Origin

```
http://localhost:8080/api/members  →  현재 페이지
http://localhost:3000/api/members  →  다른 포트 = 다른 Origin = SOP 위반 
https://localhost:8080/api/members →  다른 프로토콜 = 다른 Origin = SOP 위반 
http://other.com/api/members       →  다른 도메인 = 다른 Origin = SOP 위반 
```

## CORS (Cross-Origin Resource Sharing)

서로 다른 Origin 간에 자원을 공유할 수 있도록 **서버가 허용 범위를 명시**하는 메커니즘.  
브라우저가 요청 전에 서버에게 "이 Origin에서 요청해도 되나요?"라고 묻고(Preflight),  
서버가 허용 헤더(`Access-Control-Allow-Origin`)를 응답에 포함하면 요청이 허용된다.

### CORS가 발생하는 상황 예

**프론트엔드(Vue/React 등)가 별도 서버(포트 3000)에서 실행**되고,  
**백엔드 REST API는 포트 8080**에서 실행될 때,  
프론트에서 `fetch('/api/v1/members')`를 호출하면 **Origin이 다르므로 CORS 오류** 발생.

```
브라우저(3000) → fetch → 서버(8080)/api/v1/members
                          ↑ 다른 Origin이므로 브라우저가 차단
```

## 해결 방법 1: @CrossOrigin (컨트롤러 단위)

```java
// 특정 컨트롤러나 메서드에만 적용
@RestController
@CrossOrigin(origins = "*")  // 모든 Origin 허용
public class MemberRestController { ... }

// 특정 Origin만 허용
@CrossOrigin(origins = "http://localhost:3000")
@GetMapping("/{email}")
private ResponseEntity<?> memberDetail(@PathVariable String email) { ... }
```

## 해결 방법 2: WebMvcConfigurer (전역 설정, 권장)

```java
@Configuration
public class MvcConfigurer implements WebMvcConfigurer {

    @Override
    public void addCorsMappings(CorsRegistry registry) {
        registry.addMapping("/api/v1/**")      // 이 경로에 대해
            .allowedMethods("GET", "POST", "PUT", "DELETE")  // 이 메서드 허용
            .allowedOrigins("*");              // 모든 Origin에서 허용
    }
}
```

> `/api/v1/**` 하위 REST API 경로에만 CORS를 설정하고,  
> 기존 MVC 경로(`/auth/**` 등)에는 적용하지 않는다.

## 비교

| 방법 | 적용 범위 | 장단점 |
|---|---|---|
| `@CrossOrigin` | 컨트롤러 / 메서드 단위 | 세밀한 제어 가능, 어노테이션 분산 |
| `WebMvcConfigurer` | 전역 (경로 패턴 기반) | 한 곳에서 일괄 관리, 권장 방식 |

---

# RestClient

## 개요

Spring 6.1부터 지원하는 **서버에서 다른 서버(외부 API)를 호출**할 때 사용하는 HTTP 클라이언트.  
기존 `RestTemplate`의 후속 버전으로, **Fluent(메서드 체이닝) API** 방식으로 사용한다.

> **언제 쓰나**: 백엔드가 외부 API(공공데이터, 지도 API 등)를 대신 호출해주는 **프록시(Proxy) 패턴**에 사용

## 기본 사용 패턴

```java
// static create() 방법
RestClient client = RestClient.create("https://api.example.com");

// builder() 방법 (추가 설정 가능)
RestClient client = RestClient.builder()
    .baseUrl("https://api.example.com")
    .defaultHeader("Authorization", "Bearer " + token)
    .build();
```

## GET 요청 - 단순 문자열 반환

```java
RestClient client = RestClient.create("https://api.example.com");

String result = client
    .get()
    .uri("/data")
    .retrieve()
    .body(String.class);
```

## GET 요청 - 타입 지정 (Map 또는 DTO)

```java
// Map으로 받기
Map<String, Object> result = client
    .get()
    .retrieve()
    .body(new ParameterizedTypeReference<Map<String, Object>>() {});

// DTO로 받기
Member member = client
    .get()
    .uri("/members/1")
    .retrieve()
    .body(Member.class);
```

> `ParameterizedTypeReference`는 제네릭 타입(`List<Member>`, `Map<String, Object>` 등)을  
> 런타임에도 타입 정보가 유지되도록 전달하기 위해 사용한다.

## URI 파라미터 조합 - UriComponentsBuilder

복잡한 쿼리 파라미터가 많을 때 `UriComponentsBuilder`로 URI를 안전하게 구성한다.

```java
@Value("${api.key_vworld}")
private String vworldKey;

@GetMapping("/sidos")
private ResponseEntity<?> getSido() {

    // 1. URI 빌더로 URL + 파라미터 구성
    UriComponentsBuilder builder = UriComponentsBuilder
        .fromUriString("https://api.vworld.kr/ned/data/admCodeList")
        .queryParam("format", "json")
        .queryParam("domain", "localhost")
        .queryParam("numOfRows", "{numOfRows}")  // 플레이스홀더
        .queryParam("key", "{key}")
        .encode();

    // 2. 플레이스홀더에 실제 값 바인딩해서 URI 생성
    URI uri = builder.buildAndExpand(10, vworldKey).toUri();

    // 3. RestClient 생성 및 요청
    RestClient client = RestClient.create(uri);
    Map<String, Object> result = client
        .get()
        .retrieve()
        .body(new ParameterizedTypeReference<Map<String, Object>>() {});

    return ResponseEntity.status(HttpStatus.OK).body(Map.of("result", result));
}
```

## EtcRestController의 역할 (프록시 패턴)

**문제**: 프론트엔드(브라우저)에서 외부 공공 API를 직접 호출하면 CORS 발생  
**해결**: 백엔드가 대신 외부 API를 호출하고 결과를 프론트에 반환

```
브라우저 → /api/v1/etc/sidos → EtcRestController → Vworld API
                                         ↑ 서버 to 서버: CORS 없음
```

## RestClient vs RestTemplate

| 항목 | RestTemplate | RestClient |
|---|---|---|
| 도입 | Spring 3.x | Spring 6.1 |
| 스타일 | 메서드 직접 호출 | Fluent 체이닝 |
| 상태 | Deprecated 예정 | 현재 권장 |
| 비동기 | 미지원 (WebClient 필요) | 미지원 (WebClient 사용) |

```java
// RestTemplate 방식 (구 방식)
RestTemplate restTemplate = new RestTemplate();
String result = restTemplate.getForObject(url, String.class);

// RestClient 방식 (신 방식)
RestClient client = RestClient.create(url);
String result = client.get().retrieve().body(String.class);
```

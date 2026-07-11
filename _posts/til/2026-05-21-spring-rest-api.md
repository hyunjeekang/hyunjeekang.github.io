---
layout: post
title: "REST API 개념"
date: 2026-05-21 00:00:00 +0900
permalink: /blog/spring-rest-api/
tags: ["spring", "backend"]
source_path: "spring/rest-api.md"
last_modified_at: 2026-05-21
math: false
---

## 기존 방식 vs REST API

| 비교 항목 | 기존 방식 (MVC) | REST API |
|---|---|---|
| URL 설계 | 동작 중심 (`/member-list`, `/member-delete`) | 자원 중심 (`/api/v1/members`, `/api/v1/members/{mno}`) |
| HTTP 메서드 | 대부분 GET/POST | GET/POST/PUT/DELETE/PATCH 구분 사용 |
| 상태 관리 | 서버 세션 사용 | **무상태(Stateless)** - 세션 없음 |
| 응답 형식 | HTML (View 반환) | JSON/XML 데이터 반환 |
| 클라이언트-서버 | 강하게 결합 | 분리됨 - 프론트엔드/앱/외부 서비스 모두 가능 |
| 확장성 | 서버 의존도 높음 | 다양한 클라이언트 대응 가능 |

## REST API 3대 원칙

1. **자원 중심(Resource-Oriented)**: URL은 명사(자원)로 표현
2. **HTTP 메서드 활용**: CRUD 작업을 메서드로 구분
3. **무상태(Stateless)**: 서버가 클라이언트 상태를 저장하지 않음

## REST API URL 설계 예시

```
# 회원 관련
GET    /api/v1/members            → 회원 목록 조회
POST   /api/v1/members            → 회원 등록
GET    /api/v1/members/{email}    → 특정 회원 조회
PUT    /api/v1/members            → 회원 수정
DELETE /api/v1/members/{mno}      → 회원 삭제

# 회원의 주소 (중첩 자원)
POST   /api/v1/members/{email}/addresses        → 주소 추가
DELETE /api/v1/members/{email}/addresses/{ano}  → 주소 삭제

# 부분 수정
PATCH  /api/v1/members/{email}/profile  → 프로필 이미지만 수정
```

## HTTP 상태 코드

| 분류 | 코드 | 의미 |
|---|---|---|
| **2xx 성공** | 200 | 성공 |
| | 201 | 생성됨 (POST) |
| | 204 | 성공, 반환값 없음 (DELETE) |
| **3xx 리다이렉트** | 301 | 영구 이동 |
| | 302 | 임시 이동 |
| **4xx 클라이언트 오류** | 400 | 잘못된 요청 |
| | 401 | 인증 필요 |
| | 403 | 권한 없음 |
| | 404 | 리소스 없음 |
| | 409 | 충돌 (중복 등) |
| **5xx 서버 오류** | 500 | 서버 내부 오류 |
| | 503 | 서비스 이용 불가 |

---

## @ResponseBody

뷰(View)와 연동하지 않고 **데이터만 HTTP Response Body에 직접 전송**한다.  <br>
내부적으로 `MessageConverter`가 반환값을 JSON 등으로 변환해서 전달한다.<br>

```java
// 기존 MVC: 뷰 이름 반환
@GetMapping("/member-detail")
private String memberDetail(@RequestParam String email, Model model) {
    model.addAttribute("member", member);
    return "member/member-detail";  // JSP 뷰로 이동
}

// @ResponseBody: 데이터 직접 반환 (MessageConverter가 JSON으로 변환)
@GetMapping("/member-detail")
@ResponseBody
private Map<String, ?> memberDetail(@RequestParam String email) {
    Member member = mService.selectDetail(email);
    return Map.of("member", member);  // JSON으로 응답
}
```

## @RequestBody

HTTP Request **Body에 담긴 JSON 데이터를 Java 객체로 변환**한다.  <br>
폼 파라미터를 객체로 바인딩하는 `@ModelAttribute`와 유사한 역할이지만,  <br>
대상이 `application/x-www-form-urlencoded`가 아닌 `application/json`이다.

| 어노테이션 | Content-Type | 데이터 위치 |
|---|---|---|
| `@ModelAttribute` | `application/x-www-form-urlencoded` | 쿼리 파라미터 / 폼 바디 |
| `@RequestBody` | `application/json` | HTTP Body (JSON) |

```java
// @ModelAttribute: 폼 데이터 → 객체
@PostMapping("/member-regist")
private String registMember(@ModelAttribute Member member) { ... }

// @RequestBody: JSON 바디 → 객체
@PostMapping
private ResponseEntity<?> registMemeber(@RequestBody Member member) {
    mService.registMember(member);
    return ResponseEntity.status(HttpStatus.CREATED).body(Map.of("member", member));
}
```

> **server가 `@ModelAttribute`를 쓰는 경우** Content-Type은 `application/x-www-form-urlencoded`  
> **`@RequestBody`를 쓰는 경우** Content-Type은 `application/json`

## @RestController

`@Controller` + `@ResponseBody`가 합쳐진 어노테이션.  <br>
클래스의 **모든 메서드에 자동으로 `@ResponseBody`가 적용**된다.  <br>
REST API 컨트롤러 작성 시 사용한다.<br>

```java
// @RestController = @Controller + @ResponseBody
@RestController
@RequestMapping("/api/v1/members")
@RequiredArgsConstructor
public class MemberRestController {

    private final MemberService mService;

    @PostMapping
    private ResponseEntity<?> registMemeber(@RequestBody Member member) {
        mService.registMember(member);
        return ResponseEntity.status(HttpStatus.CREATED).body(Map.of("member", member));
    }
}
```

## @PathVariable

**URL 경로에 포함된 변수**를 메서드 파라미터로 받는다.  <br>
`{변수명}` 으로 URL에 선언하고 `@PathVariable`로 바인딩한다.<br>

```java
// URL: GET /api/v1/members/hong@hello.com
@GetMapping("/{email}")
private ResponseEntity<?> memberDetail(@PathVariable String email) {
    Member member = mService.selectDetail(email);
    if (member != null) {
        return ResponseEntity.status(HttpStatus.OK).body(Map.of("member", member));
    } else {
        return ResponseEntity.status(HttpStatus.NO_CONTENT).body(Map.of("email", email));
    }
}

// URL: DELETE /api/v1/members/42/addresses/7
// 경로 변수가 여러 개인 경우
@DeleteMapping("/{email}/addresses/{ano}")
private ResponseEntity<?> addressDelete(@PathVariable int ano, @PathVariable String email) {
    aService.deleteAddress(ano);
    Member member = mService.selectDetail(email);
    return ResponseEntity.status(HttpStatus.OK).body(Map.of("addresses", member.getAddresses()));
}
```

## ResponseEntity

HTTP 응답의 **상태 코드 + 헤더 + 바디를 직접 제어**할 수 있는 객체.  <br>
단순 데이터 반환보다 세밀한 응답 구성이 필요할 때 사용한다.<br>

```java
// 방법 1: status().body()
ResponseEntity.status(HttpStatus.OK).body(data);
ResponseEntity.status(HttpStatus.CREATED).body(data);
ResponseEntity.status(HttpStatus.NO_CONTENT).body(data);

// 방법 2: 단축 메서드
ResponseEntity.ok(data);                    // 200 OK
ResponseEntity.internalServerError().build(); // 500

// 실제 사용 예시
@GetMapping("/{email}")
private ResponseEntity<?> memberDetail(@PathVariable String email) {
    Member member = mService.selectDetail(email);
    if (member != null) {
        // 200 OK + JSON 바디
        return ResponseEntity.status(HttpStatus.OK).body(Map.of("member", member));
    } else {
        // 204 No Content + email 정보
        return ResponseEntity.status(HttpStatus.NO_CONTENT).body(Map.of("email", email));
    }
}

// 생성 성공: 201 Created
return ResponseEntity.status(HttpStatus.CREATED).body(Map.of("member", member));
```

---

# 예외처리

## @ControllerAdvice vs @RestControllerAdvice

| 어노테이션 | 대상 | 응답 |
|---|---|---|
| `@ControllerAdvice` | `@Controller` | View or ResponseBody |
| `@RestControllerAdvice` | `@RestController` | JSON (자동 @ResponseBody) |


## RestExceptionHandler

```java
@Slf4j
@RestControllerAdvice(annotations = RestController.class)  // @RestController에서 발생한 예외만 처리
@Order(Ordered.HIGHEST_PRECEDENCE)  // 여러 핸들러 중 우선순위 최고
public class RestExceptionHandler {

    @ExceptionHandler(Exception.class)
    public ProblemDetail handleException(Exception e) {
        log.error("Rest Controller Error", e);
        // ProblemDetail: RFC 7807 표준 에러 응답 형식
        return ProblemDetail.forStatusAndDetail(HttpStatus.INTERNAL_SERVER_ERROR, e.getMessage());
    }
}
```

## ProblemDetail (RFC 7807)

Spring 6 / Spring Boot 3부터 지원하는 **표준 에러 응답 형식**.  
`{type, title, status, detail, instance}` 구조로 에러 정보를 JSON으로 반환한다.

```json
{
    "type": "about:blank",
    "title": "Internal Server Error",
    "status": 500,
    "detail": "No record found for mno=999",
    "instance": "/api/v1/members/999"
}
```

```java
// 상태 코드만 설정
ProblemDetail.forStatus(HttpStatus.NOT_FOUND);

// 상태 코드 + 상세 메시지
ProblemDetail.forStatusAndDetail(HttpStatus.INTERNAL_SERVER_ERROR, e.getMessage());
```

## 커스텀 예외 클래스

```java
// RecordNotFoundException.java
public class RecordNotFoundException extends RuntimeException {
    public RecordNotFoundException(String message) {
        super(message);
    }
}
```

```java
// 핸들러에서 커스텀 예외 별도 처리 패턴 (확장 시)
@ExceptionHandler(RecordNotFoundException.class)
public ProblemDetail handleNotFound(RecordNotFoundException e) {
    return ProblemDetail.forStatusAndDetail(HttpStatus.NO_CONTENT, e.getMessage());
}

@ExceptionHandler(Exception.class)
public ProblemDetail handleException(Exception e) {
    return ProblemDetail.forStatusAndDetail(HttpStatus.INTERNAL_SERVER_ERROR, e.getMessage());
}
```

## 기존 MVC 방식과의 비교

```java
// MVC: 예외 발생 시 모델에 메시지 담고 뷰로 이동
try {
    mService.delete(mno);
} catch (DataAccessException e) {
    redirs.addFlashAttribute("alertMsg", e.getMessage());
    return "redirect:/auth/member-detail?email=" + email;
}

// REST API: try-catch 없이 예외가 @RestControllerAdvice로 전파됨
@DeleteMapping("/{mno}")
private ResponseEntity<?> memberDelete(@PathVariable int mno) {
    mService.delete(mno);  // 예외 발생 시 RestExceptionHandler가 JSON으로 처리
    return ResponseEntity.status(HttpStatus.OK).body(Map.of("mno", mno));
}
```

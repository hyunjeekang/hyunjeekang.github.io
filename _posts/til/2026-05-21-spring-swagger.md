---
layout: post
title: "Swagger (SpringDoc OpenAPI)"
date: 2026-05-21 00:00:00 +0900
permalink: /blog/spring-swagger/
tags: ["spring", "backend"]
source_path: "spring/swagger.md"
last_modified_at: 2026-05-21
math: false
---

## 개요

**어노테이션 기반 API 문서 자동 생성** 도구.  <br>
코드에 어노테이션을 달면 Swagger UI에서 API 명세를 확인하고 직접 테스트할 수 있다.

- 접속: `http://localhost:8080/swagger-ui/index.html`
- 의존성: `springdoc-openapi-starter-webmvc-ui`

## 설정 클래스

```java
@Configuration
@OpenAPIDefinition(info = @Info(
    title = "SSAFY HRM API 명세서",
    description = "API 명세서 테스트 입니다.",
    version = "v1"
))
public class SwaggerConfig {

    // API를 그룹별로 묶어서 Swagger UI에 탭으로 분리
    @Bean
    GroupedOpenApi memberOpenApi() {
        String[] paths = { "/api/v1/members/**" };
        return GroupedOpenApi.builder()
            .group("Member 관련 API")
            .pathsToMatch(paths)
            .build();
    }

    @Bean
    GroupedOpenApi otherOpenApi() {
        String[] paths = { "/api/v1/etc/**" };
        return GroupedOpenApi.builder()
            .group("기타 API")
            .pathsToMatch(paths)
            .build();
    }
}
```

## Controller 어노테이션

### @Tag - 컨트롤러 설명

```java
@Tag(name = "AuthRestController", description = "회원 관리를 위한 기능 제공")
public class AuthRestController { ... }
```

### @Operation - 메서드 설명

```java
@Operation(summary = "회원 목록 조회", description = "모든 회원의 정보를 반환한다.")
@ApiResponses({
    @ApiResponse(
        responseCode = "200",
        description = "회원 목록 조회 성공",
        content = @Content(
            mediaType = "application/json",
            array = @ArraySchema(schema = @Schema(implementation = Member.class))
        )
    ),
    @ApiResponse(responseCode = "500", description = "회원 목록 조회 실패")
})
@GetMapping
private ResponseEntity<?> memberList(@ModelAttribute SearchCondition condition) { ... }
```

```java
@GetMapping("/sidos")
@Operation(summary = "시/도조회", description = "국토교통부 디지털트윈 국도에서 시/도 정보 조회")
private ResponseEntity<?> getSido() { ... }
```

## DTO 어노테이션

### @Schema - 필드 설명

```java
@Schema(title = "Address(주소)", description = "회원의 주소 정보")
public class Address {

    @Schema(description = "주소번호로 저장 시 자동 채번", requiredMode = RequiredMode.NOT_REQUIRED)
    private int ano;

    @Schema(description = "회원번호", requiredMode = RequiredMode.REQUIRED)
    private int mno;

    @Schema(description = "타이틀(분류기준)", requiredMode = RequiredMode.REQUIRED)
    private String title;

    @Schema(
        description = "기본 주소",
        requiredMode = RequiredMode.REQUIRED,
        example = "서울특별시 강남구 테헤란로 212"
    )
    private String address;
}
```

## 어노테이션 정리

| 어노테이션 | 위치 | 역할 |
|---|---|---|
| `@OpenAPIDefinition` | 설정 클래스 | API 전체 제목/설명/버전 |
| `@Tag` | 컨트롤러 클래스 | 컨트롤러 그룹 이름/설명 |
| `@Operation` | 메서드 | API 요약/상세 설명 |
| `@ApiResponse` | 메서드 | 응답 코드별 설명 |
| `@Schema` | DTO 클래스/필드 | 모델 설명, 예시, 필수 여부 |

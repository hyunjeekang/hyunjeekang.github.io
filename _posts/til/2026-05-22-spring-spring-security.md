---
layout: post
title: "Spring Security"
date: 2026-05-22 00:00:00 +0900
permalink: /blog/spring-spring-security/
tags: ["spring", "backend"]
source_path: "spring/spring-security.md"
last_modified_at: 2026-05-22
math: true
---

---

## Spring Security를 쓰는 이유

Spring MVC만으로도 로그인은 만들 수 있다.

```java
private String login(@RequestParam String email, @RequestParam String password,
        HttpSession session, Model model) {
    try {
        Member member = mService.login(email, password);
        session.setAttribute("loginUser", member);
        return "redirect:/";
    } catch (RecordNotFoundException e) {
        model.addAttribute("alertMsg", e.getMessage());
        return "member/login-form";
    }
}
```

프로젝트가 커진다면 아래와 같은 문제가 발생할 수 있다.

- 로그인 체크 코드가 컨트롤러, 인터셉터, JSP에 여기저기 흩어진다
- 비밀번호 암호화, 권한 체크, 로그아웃, CSRF를 개발자가 하나하나 직접 챙겨야 한다
- `if (role.equals("ADMIN"))` 같은 보안 로직이 비즈니스 코드 사이에 끼어들기 시작한다

Spring Security는 이걸 **"개발자가 여기저기서 직접 관리하는 구조"에서 "프레임워크가 필터 체인으로 일관되게 관리하는 구조"로** 바꿔준다.

---

## 전체 흐름 한눈에 보기


```mermaid
flowchart TD
    A[HTTP 요청] --> B[서블릿 컨테이너]
    B --> C[DelegatingFilterProxy]
    C --> D[SecurityFilterChain]

    D --> E{로그인 요청?}

    E -- Yes --> F[UsernamePasswordAuthenticationFilter]
    F --> G[AuthenticationManager]
    G --> H[인증 성공 → SecurityContext 저장]
    H --> I[컨트롤러]

    E -- No --> J{인증 정보 있음?}
    J -- Yes --> K[인가 체크\nauthorizeHttpRequests]
    K -- 통과 --> I
    K -- 실패 --> L[403 Forbidden]

    J -- No --> M[로그인 페이지로 리다이렉트]
```

핵심은 **보안 처리가 컨트롤러보다 먼저 실행된다**는 것이다. 이로 인해 컨트롤러는 로그인 확인보다 비즈니스 로직에 집중할 수 있게 된다.

### DelegatingFilterProxy가 필요한 이유

서블릿 컨테이너는 Spring Bean을 직접 알지 못한다. <br>
그치만 Spring Security의 핵심 객체들은 죄다 Spring Bean으로 관리된다. 이 둘을 이어주는 것이 `DelegatingFilterProxy`!

```mermaid
flowchart LR
    A[서블릿 컨테이너] -->|Filter 실행| B[DelegatingFilterProxy]
    B -->|Spring Bean으로 위임| C[FilterChainProxy]
    C --> D[SecurityFilterChain]
    D --> E[Security 필터들...]

    style B stroke:#f9c74f
    style C stroke:#90be6d
```

`DelegatingFilterProxy`는 보안 로직을 직접 하는 것은 아니고 프록시 역할만 수행한다.

---

## 인증(Authentication)

### Authentication 객체

인증 정보는 `Authentication` 객체로 다룬다. 로그인 전/후로 담기는 내용이 다르다.

```mermaid
classDiagram
    class Authentication {
        +principal : 사용자 식별 정보
        +credentials : 비밀번호
        +authorities : 권한 목록
        +isAuthenticated() boolean
    }

    class UsernamePasswordAuthenticationToken {
        로그인 폼에서 주로 사용
    }

    Authentication <|-- UsernamePasswordAuthenticationToken
```

### 인증이 이루어지는 흐름

```mermaid
sequenceDiagram
    participant F as UsernamePasswordAuthenticationFilter
    participant M as AuthenticationManager (ProviderManager)
    participant P as DaoAuthenticationProvider
    participant U as UserDetailsService
    participant E as PasswordEncoder

    F->>M: authenticate(token)
    M->>P: authenticate(token) 위임
    P->>U: loadUserByUsername(email)
    U-->>P: UserDetails 반환
    P->>E: matches(rawPw, encodedPw)
    E-->>P: true / false
    P-->>M: 인증된 Authentication
    M-->>F: 인증 완료
    F->>F: SecurityContext에 저장
```

사용자 저장소(DB, 메모리, JDBC)가 바뀌어도 인증 흐름 전체를 다시 짤 필요가 없다. `UserDetailsService`만 갈아끼우면 된다!

---

## 인증 구현

### `@EnableWebSecurity`

```java
@EnableWebSecurity
@Configuration
public class CustomSecurityConfig { }
```

보안 필터 체인과 관련 설정이 Spring Context에 올라오도록 만드는 **진입점**이다.

---

### UserDetailsService: 사용자 조회 담당

**메모리 기반**(학습/프로토타입 등)

```java
@Bean
@ConditionalOnMissingBean(UserDetailsService.class)
UserDetailsService userDetailsService(PasswordEncoder pe) {
    UserDetails admin = User.builder()
            .username("admin@ssafy.com")
            .password(pe.encode("1234"))
            .roles("ADMIN")
            .build();
    return new InMemoryUserDetailsManager(admin);
}
```

`@ConditionalOnMissingBean`이 붙어 있어서 나중에 DB 기반 구현체가 등록되면 자동으로 뒤로 밀린다.

**DB 기반**(실서비스 등)

```java
@Service
@RequiredArgsConstructor
public class CustomUserDetailService implements UserDetailsService {

    private final MemberDao mDao;

    @Override
    public UserDetails loadUserByUsername(String username) throws UsernameNotFoundException {
        Member member = mDao.select(username);
        if (member == null) throw new UsernameNotFoundException(username);
        return new CustomUserDetails(member);
    }
}
```

`loadUserByUsername()`은 이름만 보면 username 하나 받는 단순 메서드 같지만, 실제로는 **"로그인 식별자를 받아 사용자 정보를 조회하는 표준 진입점"**이다. 위 코드의 경우 email을 식별자로 써서 `mDao.select(email)`을 호출한다.

예전 방식이랑 비교하면 책임이 이렇게 분리된다:

```mermaid
flowchart LR
    subgraph 이전 방식
        A["MemberService.login()\n사용자 조회 + 비밀번호 비교\n+ 성공/실패 처리 모두"]
    end

    subgraph Spring Security 방식
        B[UserDetailsService\n사용자 조회만]
        C[PasswordEncoder\n비밀번호 비교만]
        D[AuthenticationProvider\n인증 성공/실패 처리]
    end

    style A stroke:#f4a261
    style B stroke:#90be6d
    style C stroke:#90be6d
    style D stroke:#90be6d
```

---

### UserDetails: 도메인 객체를 보안 객체로 감싸기

Spring Security는 `Member`를 직접 다루지 않고 `UserDetails` 형태를 다룬다. `UserDetails`를 구현한 `CustomUserDetails`라는 래퍼를 만들어보자.

```java
public class CustomUserDetails implements UserDetails {

    private @NonNull Member member;

    @Override
    public Collection<? extends GrantedAuthority> getAuthorities() {
        List<GrantedAuthority> roles = new ArrayList<>();
        if (member.getRole() != null) {
            roles.add(new SimpleGrantedAuthority("ROLE_" + member.getRole()));
        }
        return roles;
    }

    @Override public String getPassword() { return member.getPassword(); }
    @Override public String getUsername() { return member.getEmail(); }
}
```

```mermaid
classDiagram
    class UserDetails {
        <<interface>>
        +getUsername()
        +getPassword()
        +getAuthorities()
    }

    class CustomUserDetails {
        -Member member
        +getUsername() : email
        +getAuthorities() : ROLE_xxx
        +getMember() : Member
    }

    class Member {
        -int mno
        -String email
        -String password
        -String role
        -String name
    }

    UserDetails <|.. CustomUserDetails
    CustomUserDetails o-- Member : wraps
```

`getAuthorities()`에서 `ROLE_` prefix를 붙이는 부분은 중요하다. `hasRole("USER")`는 내부적으로 `ROLE_USER`와 비교하기 때문에, 이게 안 맞으면 **로그인은 되는데 접근이 막히는** 상황이 발생할 수 있다.

---

### PasswordEncoder

```java
@Bean
PasswordEncoder passEncoder() {
    return PasswordEncoderFactories.createDelegatingPasswordEncoder();
}
```

같은 비밀번호를 두 번 인코딩해도 결과 문자열이 다를 수 있다. salt가 들어가기 때문이다.

```java
String encoded1 = passEncoder.encode("1234");
String encoded2 = passEncoder.encode("1234");

passEncoder.matches("1234", encoded1); // true
passEncoder.matches("1234", encoded2); // true
encoded1.equals(encoded2);             // 보통 false
```

그래서 `equals()` 비교는 의미가 없고 반드시 `matches()`를 써야 한다. 

비밀번호 변경 시 현재 비밀번호 입력 로직을 구현할 때 아래와 같이 구현해볼 수 있다.

```java
public void changePassword(String currentPw, String newPw, CustomUserDetails details) {
    if (!passEncoder.matches(currentPw, details.getPassword())) {
        throw new IllegalArgumentException("현재 비밀번호가 틀렸습니다");
    }
    member.setPassword(passEncoder.encode(newPw));
}
```

---

### 회원가입 시 비밀번호 인코딩: AOP 활용

```java
@Aspect
@Component
@RequiredArgsConstructor
public class MemberAspect {

    private final PasswordEncoder pe;

    @Before("execution(* com.ssafy..MemberService.registMember(*)) && args(member)")
    public void encodeMemberPassword(Member member) {
        member.setPassword(pe.encode(member.getPassword()));
    }
}
```

```mermaid
sequenceDiagram
    participant C as Controller
    participant Proxy as AOP Proxy (MemberAspect)
    participant S as MemberService

    C->>Proxy: registMember(member) 호출
    Proxy->>Proxy: @Before advice 실행\nmember.setPassword(encoded)
    Proxy->>S: 실제 registMember(member) 실행
    S-->>C: 완료
```

컨트롤러에서 매번 `encode()` 호출 하지 않아도 되며, 서비스가 암호화 책임까지 갖지 않아도 된다. <br>
AOP: **횡단 관심사를 모으자!** 

---

## 인가(Authorization): 이 요청을 해도 되는가?

인증이 "누구인지"라면 인가는 "무엇을 할 수 있는지"다.

### URL 기반 인가

```java
http.authorizeHttpRequests(request -> request
        .requestMatchers("/secured/user/**").hasRole("USER")
        .requestMatchers("/secured/admin/**").hasRole("ADMIN")
        .requestMatchers("/auth/**").authenticated()
        .anyRequest().permitAll());
```

```mermaid
flowchart TD
    A[요청 URL 체크] --> B{"/secured/admin/**"?}
    B -- Yes --> C{ADMIN 권한?}
    C -- Yes --> G[통과]
    C -- No --> H[403]

    B -- No --> D{"/secured/user/**"?}
    D -- Yes --> E{USER 권한?}
    E -- Yes --> G
    E -- No --> H

    D -- No --> F{"/auth/**"?}
    F -- Yes --> I{로그인 여부?}
    I -- Yes --> G
    I -- No --> J[로그인 페이지]

    F -- No --> G
```

보안 규칙이 컨트롤러 안에 흩어지지 않고 **설정 한 곳에 모인다**는 게 핵심!

---

### RoleHierarchy: 계층적 Role 관리

```java
@Bean
RoleHierarchy roleHierachy() {
    return RoleHierarchyImpl.withDefaultRolePrefix()
            .role("ADMIN").implies("USER")
            .role("USER").implies("GUEST")
            .build();
}
```

```mermaid
flowchart TD
    A[ADMIN] -->|포함| B[USER]
    B -->|포함| C[GUEST]

    style A stroke:#e63946
    style B stroke:#457b9d
    style C stroke:#a8dadc
```

---

## 메서드 보안: URL 보안만으론 부족할 때

URL 보안은 요청 경로 기준, 메서드 보안은 Bean 메서드 호출 자체를 보호한다.

```java
@GetMapping("/user")
@Secured("ROLE_USER")
public String forUser() { return "secured/user/user"; }

@GetMapping("/admin")
@Secured("ROLE_ADMIN")
public String forAdmin() { return "secured/admin/admin"; }
```

```mermaid
flowchart LR
    subgraph URL 보안
        direction TB
        A[HTTP 요청] --> B[SecurityFilterChain]
        B -->|URL 규칙 위반| C[차단]
        B -->|통과| D[컨트롤러]
    end

    subgraph 메서드 보안
        direction TB
        E[컨트롤러 메서드 호출] --> F[AOP Proxy]
        F -->|권한 부족| G[차단]
        F -->|통과| H[실제 메서드 실행]
    end

    style C stroke:#e63946
    style G stroke:#e63946
```

---

## 로그인 폼은 누가 처리하나

Spring Security 적용 전에는 컨트롤러 `@PostMapping("/login")`이 직접 받았다. 

```java
// @PostMapping("/login")
private String login(@RequestParam String email, @RequestParam String password, ...)
```

Spring Security 적용 후에는 `UsernamePasswordAuthenticationFilter`가 대신 처리한다. HTML 폼은 그대로지만 처리 주체가 달라진다.

```mermaid
flowchart TD
    A["&lt;form action='/member/login'&gt;"]
    B["UsernamePasswordAuthenticationFilter\n(loginProcessingUrl: /member/login)"]
    C[loadUserByUsername email]
    D[PasswordEncoder.matches]
    E{성공?}
    F[SecurityContext 저장\n→ defaultSuccessUrl]
    G[failureUrl 이동]

    A --> B
    B --> C
    C --> D
    D --> E
    E -- Yes --> F
    E -- No --> G
```

Spring Security는 **로그인 화면을 만들어 주는 게 아니라** 개발자가 만든 로그인 폼의 제출을 인증 파이프라인에 태워주는 것!

---

## 로그아웃, CSRF, remember-me

```java
http.logout(customizer -> customizer
        .logoutUrl("/member/logout")
        .invalidateHttpSession(true)
        .logoutSuccessUrl("/"));

http.csrf(csrf -> csrf.disable());

http.rememberMe(remember -> remember.tokenValiditySeconds(60 * 1));
```

로그아웃은 단순해 보이지만 상태 변경 요청이라서 Spring Security는 기본적으로 CSRF 보호와 함께 본다. 

remember-me는 브라우저를 닫거나 세션이 끊긴 뒤에도 일정 시간 동안 다시 로그인 안 해도 되는 보조 인증 기능이다. <br>쿠키 기반으로 동작하고 내부적으로는 전용 `AuthenticationProvider`와 토큰 저장 방식이 따로 있다.

---

## SecurityContext와 @AuthenticationPrincipal

인증이 끝나면 결과가 `SecurityContext`에 들어간다.

```mermaid
flowchart LR
    A[인증 성공] --> B[SecurityContextHolder]
    B --> C[SecurityContext]
    C --> D[Authentication]
    D --> E[CustomUserDetails\n= 현재 로그인 사용자]

    F["@AuthenticationPrincipal\nCustomUserDetails details"] -.->|꺼내서 사용| E
```

컨트롤러에서 이렇게 쓴다:

```java
@GetMapping("/user")
public String user(@AuthenticationPrincipal UserDetails details) {
    log.debug("로그인 정보: {}, {}", details.getUsername(), details.getAuthorities());
    if (details instanceof CustomUserDetails cuser) {
        Member member = cuser.getMember();
    }
    return "secured/user/user";
}
```

예전에는 `(Member) session.getAttribute("loginUser")`로 꺼내 썼다. 세션 키 이름을 직접 알고 있어야 했고, 테스트하기도 번거로웠다. `@AuthenticationPrincipal`은 **SecurityContext에서 프레임워크가 꺼내주는 방식**이라 훨씬 깔끔하다.

---

## JSP에서 인증 상태 읽기

헤더 JSP에 예전 방식과 Security 방식이 나란히 있다.

**예전 방식 (세션 직접 읽기):**
```jsp
<c:if test="${empty loginUser}">
  <a href="${root}/member/login-form">로그인</a>
</c:if>
```

**Spring Security taglib 방식:**
```jsp
<sec:authorize access="!isAuthenticated()">
  <a href="${root}/member/login-form">로그인</a>
</sec:authorize>

<sec:authorize access="isAuthenticated()">
  <sec:authentication property="principal.member.name" var="name" />
  <a href="${root}/auth/member-detail?email=...">${name}</a>
</sec:authorize>
```

JSTL 방식은 세션 키 이름에 의존하지만, Security taglib은 인증 컨텍스트에 직접 접근한다. 화면, 컨트롤러, 필터가 **같은 인증 원천**을 바라보게 된다.

---

## 테스트!

Spring Security의 장점이 테스트에서 가장 잘 보인다.

```java
// 인증 안 된 사용자 → 리다이렉트
mockMvc.perform(get("/secured/admin"))
        .andExpect(status().is3xxRedirection());

// USER 권한으로 접근
@WithMockUser(roles = "USER")
void userRoleTest() throws Exception {
    mockMvc.perform(get("/secured/user")).andExpect(status().isOk());
    mockMvc.perform(get("/secured/admin")).andExpect(status().isForbidden());
}
```

`@WithMockUser`가 실제 로그인 없이 `SecurityContext`에 가짜 인증 사용자를 넣어줘서 빠르게 보안 규칙만 검증할 수 있다.

---

## 정리

Spring Security는 **인증과 인가를 컨트롤러 안의 수동 코드에서 꺼내서 필터 체인 + 보안 컨텍스트 + 프록시 메커니즘으로 표준화하는 프레임워크**이다.

| | 예전 방식 | Spring Security |
|---|---|---|
| 로그인 처리 | `@PostMapping` 컨트롤러 | `UsernamePasswordAuthenticationFilter` |
| 현재 사용자 | `session.getAttribute("loginUser")` | `@AuthenticationPrincipal` |
| 비밀번호 비교 | `equals()` | `PasswordEncoder.matches()` |
| 접근 제어 | 인터셉터, 컨트롤러 내 분기 | `SecurityFilterChain`, `@Secured` |
| 로그아웃 | `session.invalidate()` | `logout()` 설정 |

내부적으로 두 가지 프록시가 핵심 역할을 한다.

```mermaid
flowchart TD
    subgraph 요청 처리 레이어
        A[DelegatingFilterProxy] -->|서블릿 → Spring 연결| B[SecurityFilterChain]
    end

    subgraph 메서드 레이어
        C["AOP / Method Security Proxy"] -->|메서드 호출 전 권한 검사| D[실제 메서드]
    end
```
 **요청이 들어오면 누가 먼저 가로채고, 누가 인증하고, 어디에 저장하고, 누가 권한을 검사하는가**를 생각해보자!

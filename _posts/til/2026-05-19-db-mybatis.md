---
layout: post
title: "MyBatis"
date: 2026-05-19 00:00:00 +0900
permalink: /blog/db-mybatis/
tags: ["db", "backend"]
source_path: "db/mybatis.md"
last_modified_at: 2026-05-19
math: true
---

---

## 1. MyBatis?

기존 JDBC로 DB를 다루면 매번 반복 코드가 필요했다.

```java
// 기존 JDBC 방식
Connection conn = DriverManager.getConnection(url, user, pw); // 직접 연결 열고
PreparedStatement pst = conn.prepareStatement("select * from member where email=?");
pst.setString(1, email);                                      // 직접 파라미터 세팅
ResultSet rs = pst.executeQuery();
Member m = new Member();
m.setEmail(rs.getString("email"));                           // 직접 결과 매핑
m.setName(rs.getString("name"));
// ... 컬럼마다 반복
conn.close();                                                 // 직접 연결 닫기
```

MyBatis는 이 반복 코드를 없애준다.

| 역할 | JDBC | MyBatis |
|---|---|---|
| Connection 관리 | 직접 열고 닫기 | Spring이 자동 관리 |
| 파라미터 세팅 | `pst.setString(1, ...)` | `#{email}` 선언으로 자동 |
| 결과 매핑 | rs.get...() 반복 | resultType / resultMap으로 자동 |
| 예외 처리 | `throws SQLException` 강제 | RuntimeException(DataAccessException)으로 자동 변환 |
| SQL 위치 | Java 코드 안 (문자열) | XML 파일로 분리 |

---

## 2. 전체 동작 흐름

```
[요청]
   ↓
Controller
   ↓
Service  (@Transactional 시작 → 트랜잭션)
   ↓
DAO 인터페이스 (MemberDao, AddressDao)
   ↓
  [MyBatis 내부]
  ① @MapperScan이 DAO 인터페이스를 찾는다
  ② 런타임에 Proxy 객체를 자동 생성 (구현 클래스 불필요)
  ③ 메서드 호출 → XML mapper에서 id가 일치하는 SQL을 찾는다
  ④ SqlSessionTemplate이 HikariCP에서 Connection을 가져온다
  ⑤ PreparedStatement로 SQL 실행 (#{} → ? 로 변환)
  ⑥ ResultSet → DTO 자동 매핑
  ⑦ Connection을 Pool에 반납
   ↓
DB (MySQL)
```

---

## 3. 설정 파일들 (application.properties)

```properties
spring.datasource.driver-class-name=com.mysql.cj.jdbc.Driver
spring.datasource.url=jdbc:mysql://localhost:3306/dataurl?serverTimezone=UTC
spring.datasource.username=username
spring.datasource.password=password

# HikariCP Connection Pool 설정
spring.datasource.hikari.minimum-idle=3                 # 유지할 최소 연결 수
spring.datasource.hikari.maximum-pool-size=5            # 최대 동시 연결 수
spring.datasource.hikari.idle-timeout=300000            # 유휴 연결 유지 시간 (5분)
spring.datasource.hikari.connection-timeout=600000      # 연결 대기 시간 (10분, 초과 시 예외)

# Mybatis 관련 설정
mybatis.type-aliases-package=com.*.dto       # 패키지 내 클래스를 단순 이름으로 참조 가능
mybatis.mapper-locations=classpath:/mappers/**/*.xml    # XML mapper 파일 위치
```

**HikariCP 동작 방식:**
```
Pool: [conn1] [conn2] [conn3]  ← minimum-idle(3)개 항상 유지

요청 들어오면 → Pool에서 연결 꺼냄 → DB 작업 → 연결 반납
동시 요청 5개 초과 → 6번째 요청은 connection-timeout 동안 대기 → 타임아웃 시 예외
```

**type-aliases-package 효과:**  
`com.model.dto.Member` → XML에서 그냥 `Member`로 쓸 수 있게 된다.

---

## 4. 설정 클래스 (@MapperScan)

```java
// ApplicationConfig.java
@Configuration
@MapperScan(basePackageClasses = MemberDao.class)
public class ApplicationConfig {}
```

`basePackageClasses = MemberDao.class` → MemberDao가 있는 패키지(`com.model.dao`)를 스캔해서 `@Mapper` 붙은 인터페이스를 모두 찾는다.

찾은 인터페이스마다 **런타임에 Proxy 구현체를 자동 생성**해서 Spring Bean으로 등록한다.
→ 개발자가 DAO 구현 클래스를 직접 작성하지 않아도 됨

---

## 5. DAO 인터페이스 (Mapper)

```java
// MemberDao.java
@Mapper
public interface MemberDao {
    int insert(Member member);
    int update(Member member);
    int delete(int mno);
    int updateProfile(String email, byte[] profile);
    Member select(String email);
    List<Member> searchAll();
    Member selectDetail(String email);
    int getTotalCount(SearchCondition condition);
    List<Member> search(SearchCondition condition);
}
```

**기존 JDBC DAO와의 차이점**
- `Connection` 파라미터가 없다 → Spring이 관리
- `throws SQLException`이 없다 → MyBatis가 RuntimeException으로 변환
- 구현 클래스가 없다 → MyBatis Proxy가 런타임에 생성

---

## 6. XML Mapper — SQL 작성

XML 파일은 `src/main/resources/mappers/` 아래에 위치한다.

### 6-1. 파일 구조

```xml
<?xml version="1.0" encoding="UTF-8" ?>
<!DOCTYPE mapper
  PUBLIC "-//mybatis.org//DTD Mapper 3.0//EN"
  "https://mybatis.org/dtd/mybatis-3-mapper.dtd">

<!-- namespace = 연결할 DAO 인터페이스의 풀 경로 -->
<mapper namespace="com.model.dao.MemberDao">
    ...
</mapper>
```

`namespace` + `id` 조합으로 DAO 메서드와 SQL이 연결된다.  
예: `com.model.dao.MemberDao.insert` → `id="insert"`인 `<insert>` 태그

---

## 7. CRUD 작성

### INSERT

```xml
<!-- member.xml -->
<insert id="insert" parameterType="Member" useGeneratedKeys="true" keyProperty="mno">
    insert into member(email, name, password)
    values(#{email}, #{name}, #{password})
</insert>
```

| 속성 | 의미 |
|---|---|
| `id` | DAO 메서드 이름과 일치해야 함 |
| `parameterType` | 생략 가능 (메서드 파라미터에서 추론) |
| `useGeneratedKeys="true"` | DB가 자동 생성한 PK를 돌려받는다 |
| `keyProperty="mno"` | 돌려받은 PK를 `member.mno` 필드에 세팅 |

**내부 처리 과정:**
```
mDao.insert(member) 호출
    ↓
MyBatis가 #{email}, #{name}, #{password}를 ?로 변환
    → PreparedStatement: INSERT INTO member(email, name, password) VALUES(?, ?, ?)
    ↓
pst.setString(1, member.getEmail())  ← #{email} → getter 호출
pst.setString(2, member.getName())
pst.setString(3, member.getPassword())
    ↓
pst.executeUpdate() 실행 → DB가 AUTO_INCREMENT로 mno 생성
    ↓
useGeneratedKeys="true" → LAST_INSERT_ID() 조회
keyProperty="mno"       → member.setMno(생성된값) 호출
    ↓
반환값: 영향받은 row 수 (성공 시 1)
```

**test**
```java
// MemberDaoTest.java
Member member = Member.builder().name("hong").email("abc@hello.com").password("1234").build();
int result = mDao.insert(member);
Assertions.assertEquals(1, result);
Assertions.assertNotEquals(0, member.getMno());  // insert 후 mno가 채워졌는지 확인
```
insert 전에는 `member.mno == 0`이지만, insert 후 `useGeneratedKeys`가 DB에서 생성된 mno를 member 객체에 자동으로 채워준다.

---

### UPDATE / DELETE

```xml
<!-- member.xml -->
<update id="update">
    update member set
    name=#{name}, password=#{password}, role=#{role}, refresh=#{refresh}
    where email=#{email}
</update>

<delete id="delete">
    delete from member where mno=#{mno}
</delete>

<update id="updateProfile">
    update member set profile=#{profile}
    where email=#{email}
</update>
```

`parameterType`는 생략 가능하다. 
<br>`#{프로퍼티명}`은 파라미터 객체의 getter를 호출한다. 
<br>단일 기본형 파라미터(`int mno`)는 `#{mno}` 대신 `#{아무이름}` 이라고 써도 된다.

**test**
```java
// MemberDaoTest.java
int result = mDao.delete(99);
Assertions.assertEquals(1, result);   // 삭제 성공 → 1

result = mDao.delete(-1);
Assertions.assertEquals(0, result);   // 해당 row 없음 → 0
```

---

### SELECT — resultType

```xml
<!-- member.xml -->
<select id="select" resultType="Member">
    select * from member where email=#{email}
</select>
```

`resultType="Member"` → type-aliases-package 설정 덕분에 `com.model.dto.Member` 대신 짧게 쓸 수 있다.

**내부 처리 과정:**
```
mDao.select("admin@hello.com") 호출
    ↓
PreparedStatement: SELECT * FROM member WHERE email = ?
파라미터 세팅: setString(1, "admin@hello.com")
    ↓
ResultSet (row 1개):
  mno=1 | email="admin@hello.com" | name="관리자" | password="1234" | ...
    ↓
resultType="Member" → Member 인스턴스 생성 (new Member())
컬럼명과 필드명 비교 (대소문자 무시):
  mno       → member.setMno(1)
  email     → member.setEmail("admin@hello.com")
  name      → member.setName("관리자")
  password  → member.setPassword("1234")
    ↓
ResultSet 비어있으면 → null 반환
```

**자동 매핑 규칙:** 컬럼명과 DTO 필드명이 **완전히 같을 때** 자동으로 매핑된다.  
`member` 테이블의 `name` → `Member.name` (일치 → OK)  
`address` 테이블의 `detail_address` → `Address.detailAddress` (불일치 → 매핑 안 됨)

**test**
```java
// MemberDaoTest.java
Member selected = mDao.select("admin@hello.com");
Assertions.assertEquals("관리자", selected.getName());

selected = mDao.select("notExist");
Assertions.assertNull(selected);  // 결과 없으면 null 반환
```

---

## 8. ResultMap — 매핑 규칙 직접 지정

### 왜 필요한가?

`resultType`은 컬럼명 = 필드명일 때만 동작한다.  
다음 두 경우에는 `resultMap`이 필요하다:
1. 컬럼명과 필드명이 다를 때 (`detail_address` ↔ `detailAddress`)
2. JOIN 결과를 객체 안의 객체로 담아야 할 때 (연관관계 매핑)

### 기본 resultMap

```xml
<!-- member.xml, address.xml -->

<!-- Member 기본 resultMap -->
<resultMap type="Member" id="memberMap" autoMapping="true">
    <id column="mno" property="mno"/>
    <!-- autoMapping="true" 이므로 컬럼명=필드명인 나머지는 자동 매핑 -->
</resultMap>

<!-- Address 기본 resultMap -->
<resultMap type="Address" id="addressMap" autoMapping="true">
    <id column="ano" property="ano"/>
    <result column="detail_address" property="detailAddress"/>  <!-- 이름이 달라서 명시 필요 -->
</resultMap>
```

| 태그 | 역할 |
|---|---|
| `<id>` | PK 컬럼 매핑. collection에서 동일 row 묶을 때 식별자로 사용됨 |
| `<result>` | 일반 컬럼 매핑 |
| `autoMapping="true"` | 선언 안 된 나머지 컬럼들은 이름 기반으로 자동 매핑 |

**내부 처리 과정 (autoMapping):**
```
ResultSet row:
  ano=1 | mno=3 | title="집" | detail_address="101호"
    ↓
<id column="ano" property="ano"/>
  → address.setAno(1)  ← 명시적으로 선언된 PK

<result column="detail_address" property="detailAddress"/>
  → address.setDetailAddress("101호")  ← 컬럼명≠필드명이라 명시 필요

autoMapping="true" → 나머지 컬럼들:
  mno   → address.setMno(3)    (이름 일치 → 자동)
  title → address.setTitle("집") (이름 일치 → 자동)
```

**searchAll**
```xml
<select id="searchAll" resultMap="memberMap">
    select * from member
    order by mno desc
</select>
```

**test**
```java
List<Member> members = mDao.searchAll();
Assertions.assertEquals("100@hello.com", members.get(0).getEmail()); // mno 내림차순이므로 가장 큰 mno
```

---

## 9. ResultMap — 연관관계 매핑 (JOIN)

### has-one: association (N:1, N쪽에서 1 참조)

Address는 Member를 1개 갖는다 (`Address.member`).

```
address 테이블  JOIN  member 테이블
   ano, mno, ...     mno, name, email, ...
```

```xml
<!-- address.xml -->
<resultMap type="Address" id="addressMemberMap" extends="addressMap" autoMapping="true">
    <association property="member" column="mno"
        resultMap="com.model.dao.MemberDao.memberMap"
        autoMapping="true"/>
</resultMap>

<select id="selectDetail" resultMap="addressMemberMap">
    select a.*, m.* from address a join member m using(mno)
    where ano=#{ano}
</select>
```

| 속성 | 의미 |
|---|---|
| `property="member"` | Address 객체의 어떤 필드에 넣을지 |
| `column="mno"` | JOIN 기준 컬럼 |
| `resultMap="..."` | 다른 mapper의 resultMap 재사용 (namespace.id) |
| `extends="addressMap"` | 기존 resultMap을 상속해서 확장 |

**내부 처리 과정:**
```
SELECT a.*, m.* FROM address a JOIN member m USING(mno) WHERE ano=1

DB 결과 (row 1개):
  ano=1 | mno=3 | title="집" | detail_address="101호" | name="김싸피" | email="kim@hello.com"
    ↓
addressMemberMap 적용:
  [addressMap 부분] → Address 기본 필드 채움
    address.setAno(1)
    address.setMno(3)
    address.setTitle("집")
    address.setDetailAddress("101호")

  [<association property="member"> 부분]
    → mno 컬럼 기준으로 Member 객체 별도 생성
    → memberMap 규칙 적용:
        member.setMno(3)
        member.setName("김싸피")
        member.setEmail("kim@hello.com")
    → address.setMember(member)  ← Address.member 필드에 주입
    ↓
최종 결과:
Address {
    ano=1, mno=3, title="집", detailAddress="101호",
    member=Member { mno=3, name="김싸피", email="kim@hello.com" }
}
```

**test**
```java
// AddressDaoTest.java
Address address = aDao.selectDetail(1);
Assertions.assertEquals("멀티캠퍼스", address.getDetailAddress());
Assertions.assertEquals("admin@hello.com", address.getMember().getEmail());
//                                                  ↑ Address 안의 Member 객체로 접근
```

---

### has-many: collection (1쪽에서 N 목록 참조)

Member는 Address 목록을 갖는다 (`Member.addresses`).

```
member 테이블  LEFT JOIN  address 테이블
   mno, name, ...          ano, mno, ...
```

LEFT JOIN이므로 주소 없는 member도 결과에 포함된다 (address 컬럼은 null).

```xml
<!-- member.xml — selectDetail을 위한 resultMap -->
<resultMap type="Member" id="memberAddressMap" extends="memberMap" autoMapping="true">
    <collection property="addresses" column="mno"
        resultMap="com.model.dao.AddressDao.addressMap"
        ofType="Address"
        notNullColumn="ano"/>   <!-- ano가 null이면 List에 추가하지 않음 (주소 없는 경우) -->
</resultMap>

<select id="selectDetail">
    select m.*, a.*
    from member m left join address a using(mno)
    where m.email=#{email}
</select>
```

**내부 처리 과정:**
```
SELECT m.*, a.* FROM member m LEFT JOIN address a USING(mno) WHERE m.email="admin@hello.com"

DB 결과 (row 2개 — 주소가 2개라서):
  mno=1 | name="관리자" | email="admin@hello.com" | ano=1 | title="기본" | detail_address="..."
  mno=1 | name="관리자" | email="admin@hello.com" | ano=2 | title="회사" | detail_address="..."
    ↓
MyBatis가 row를 순서대로 처리:

[row 1 처리]
  <id column="mno"> 값 = 1 → 이 mno를 가진 Member 객체가 없음 → 새로 생성
  memberMap 적용:
    member.setMno(1), member.setName("관리자"), member.setEmail("admin@hello.com")
  <collection> 적용:
    ano=1이 null이 아님 (notNullColumn="ano") → Address 생성해서 리스트에 추가
    member.addresses = [Address{ano=1, title="기본"}]

[row 2 처리]
  <id column="mno"> 값 = 1 → 이미 mno=1인 Member 객체가 존재 → 재사용
  Member 필드는 다시 세팅하지 않음
  <collection> 적용:
    ano=2 → Address 생성해서 기존 리스트에 추가
    member.addresses = [Address{ano=1}, Address{ano=2}]
    ↓
최종 결과 (List가 아니라 Member 1개):
Member {
    mno=1, name="관리자", email="admin@hello.com",
    addresses=[
        Address{ ano=1, title="기본" },
        Address{ ano=2, title="회사" }
    ]
}
```

`<id>` 태그가 핵심: MyBatis가 `mno`가 같은 row를 "같은 객체"로 인식해서 새로 만들지 않고 기존 객체에 주소만 추가함.  
`notNullColumn="ano"` → LEFT JOIN 결과에서 ano가 null(주소 없는 회원)이면 빈 Address 객체를 리스트에 넣지 않음.

**test**
```java
// MemberDaoTest.java
Member member = mDao.selectDetail("admin@hello.com");
Assertions.assertEquals(2, member.getAddresses().size());  // 주소 2개

member = mDao.selectDetail("099@hello.com");
Assertions.assertEquals(0, member.getAddresses().size());  // 주소 없음 → notNullColumn 덕분에 빈 List
```

---

## 10. 파라미터 전달 방법

### #{} vs ${}

| 표기법 | 변환 방식 | SQL Injection |
|---|---|---|
| `#{value}` | `?` (PreparedStatement) | 안전 |
| `${value}` | 문자열 직접 삽입 | **위험** |

`#{}` → MyBatis가 내부적으로 `?`로 바꾸고 PreparedStatement에 값을 세팅  
`${}` → SQL 문자열에 그대로 이어붙임

```xml
<!-- #{} 사용 O -->
select * from member where email=#{email}
-- 실제 실행: select * from member where email=?  (값: 'admin@hello.com')

<!-- ${} 사용 XXX -->
select * from member where email='${email}'
-- 실제 실행: select * from member where email='admin@hello.com'
-- 만약 email = "' OR '1'='1" 이면 → 모든 row 노출 (SQL Injection)
```

**컬럼명은 `${}` 사용 불가피하지만 반드시 검증 필요하다.**
```java
// SearchCondition.java 에서 실제 구현
private static final Set<String> ALLOWED_KEYS = Set.of("name", "email");

public String normalizedKey() {
    if (key == null || key.isBlank()) return null;
    String normalized = key.trim().toLowerCase();
    return ALLOWED_KEYS.contains(normalized) ? normalized : null;  // 허용 목록에 없으면 null
}
```
컬럼명은 `?`로 치환될 수 없기 때문에 `${}`를 쓸 수밖에 없는데, 이때는 반드시 허용된 값인지 검증해야 한다.

---

### 파라미터 종류별 `#{}`

| 파라미터 타입 | XML에서 쓰는 방법 |
|---|---|
| 기본형 / String (1개) | `#{아무이름}` (이름 관계없음) |
| DTO 객체 | `#{필드명}` → getter 호출 |
| Map | `#{key명}` → map.get("key명") |
| 파라미터 2개 이상 | `@Param("이름")` 어노테이션 필요 |

**DTO 파라미터 예시:**
```xml
<!-- member.xml -->
<insert id="insert" parameterType="Member">
    insert into member(email, name, password)
    values(#{email}, #{name}, #{password})
    --  ↑ Member.getEmail(), Member.getName(), Member.getPassword() 호출
</insert>
```

**Map 파라미터 예시**
```java
// AddressDao.java
public List<Address> queryStructureChange(Map<String, Object> param);

// 호출
aDao.queryStructureChange(Map.of("key", "title", "word", "기본"));
```
```xml
<!-- address.xml -->
<select id="queryStructureChange" resultMap="addressMap">
    select * from address where ${key}=#{word}
    -- key는 컬럼명이므로 ${}   (화이트리스트 검증 필요!)
    -- word는 값이므로 #{}      (PreparedStatement로 안전)
</select>
```

테스트에서 SQL Injection 시도가 왜 막히는지:
```java
// AddressDaoTest.java
address = aDao.queryStructureChange(Map.of("key", "1=1 or mno", "word", "100"));
Assertions.assertEquals(2, address.size());  // ${key} 때문에 SQL이 변형되어 모든 row 반환
// → 이것이 ${}의 위험성. key는 반드시 화이트리스트로 검증해야 함.
```

---

## 11. SqlSession과 Proxy

```java
// ConfigTest.java
@Autowired
SqlSessionTemplate template;  // MyBatis의 핵심 실행 객체

@Autowired
TransactionManager tm;        // 트랜잭션 관리
```

**동작 순서:**

```
@MapperScan 감지
    → MemberDao.class 발견 (인터페이스)
    → MapperFactoryBean 생성
    → SqlSessionFactory에서 Mapper Proxy 생성
    → Spring IoC 컨테이너에 MemberDao Bean으로 등록

mDao.insert(member) 호출 시 내부:
    1. Proxy가 메서드명 "insert" 확인
    2. namespace(MemberDao 풀 경로) + "insert" → XML에서 SQL 찾기
    3. SqlSessionTemplate.insert() 실행
    4. HikariCP에서 Connection 획득
    5. PreparedStatement 생성 및 #{} → ? 치환 후 파라미터 세팅
    6. 실행 → ResultSet
    7. resultType/resultMap 기준으로 DTO 매핑
    8. Connection → Pool 반납
```

**Proxy 존재 확인:**
```java
// MemberDaoTest.java 에서 확인 가능
System.out.println(mDao.getClass()); 
// 출력: class com.sun.proxy.$Proxy** (Proxy 클래스임을 확인)
```

---

## 12. 설정 전체 연결 흐름 정리

```
application.properties
    datasource URL/username/password
    hikari pool 설정
    mybatis.mapper-locations → XML 파일 위치
    mybatis.type-aliases-package → DTO 패키지
         ↓
ApplicationConfig.java
    @MapperScan(basePackageClasses = MemberDao.class)
    → com.model.dao 패키지 스캔
         ↓
MemberDao.java (인터페이스, @Mapper)
    → 런타임에 Proxy 구현체 생성 → Spring Bean 등록
         ↓
mappers/member.xml
    namespace="com.model.dao.MemberDao"
    id = DAO 메서드명
    #{} = 파라미터
    resultType / resultMap = 반환 타입
         ↓
MySQL (HikariCP Pool을 통해 연결)
```

---

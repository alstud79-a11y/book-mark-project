const menuButton = document.querySelector(".menu-btn");
const navigation = document.querySelector("nav");

if (menuButton) {
  menuButton.addEventListener("click", () => navigation.classList.toggle("open"));
}

const observer = new IntersectionObserver((entries) => {
  entries.forEach((entry) => {
    if (entry.isIntersecting) entry.target.classList.add("show");
  });
}, { threshold: 0.08 });

document.querySelectorAll(".section, .genre-row").forEach((element) => {
  observer.observe(element);
});

const videoFilterButtons = document.querySelectorAll(".video-filter button");
videoFilterButtons.forEach((button) => {
  button.addEventListener("click", () => {
    videoFilterButtons.forEach((item) => item.classList.remove("active"));
    button.classList.add("active");
    document.querySelectorAll(".video-card").forEach((card) => {
      card.style.display =
        button.textContent === "전체" || card.dataset.genre === button.textContent
          ? "block"
          : "none";
    });
  });
});

const modal = document.querySelector("#videoModal");
const previewVideo = document.querySelector("#previewVideo");
const videoTitle = document.querySelector("#videoTitle");
const videoHelp = document.querySelector("#videoHelp");

function closeVideoModal() {
  if (!modal) return;
  previewVideo.pause();
  previewVideo.removeAttribute("src");
  modal.classList.remove("open");
  modal.setAttribute("aria-hidden", "true");
}

document.querySelectorAll(".video-card").forEach((card) => {
  card.addEventListener("click", () => {
    videoTitle.textContent = `${card.dataset.title} 프리뷰`;
    previewVideo.src = card.dataset.video;
    videoHelp.textContent = "영상 파일을 불러오는 중입니다.";
    modal.classList.add("open");
    modal.setAttribute("aria-hidden", "false");
    previewVideo.play().catch(() => {});
  });
});

if (modal) {
  modal.querySelector(".modal-close").addEventListener("click", closeVideoModal);
  modal.addEventListener("click", (event) => {
    if (event.target === modal) closeVideoModal();
  });
}

if (previewVideo) {
  previewVideo.addEventListener("loadeddata", () => {
    videoHelp.textContent = "영상 재생 준비가 완료되었습니다.";
  });
  previewVideo.addEventListener("error", () => {
    videoHelp.textContent =
      "영상 파일이 아직 없습니다. static/videos 폴더에 book1.mp4부터 book8.mp4까지 넣어 주세요.";
  });
}

const easyButton = document.querySelector("#easyButton");
if (easyButton) {
  easyButton.addEventListener("click", async () => {
    const resultBox = document.querySelector("#easyResult");
    const text = document.querySelector("#originalDescription").textContent.trim();
    const previewSection = document.querySelector("#previewSection");
    const aiImageLoading = document.querySelector("#aiImageLoading");
    const moodImage = document.querySelector("#moodImage");
    const imageStatus = document.querySelector("#imageStatus");
    previewSection.hidden = false;
    previewSection.classList.add("is-making");
    aiImageLoading.hidden = false;
    moodImage.hidden = true;
    previewSection.scrollIntoView({ behavior: "smooth", block: "center" });
    easyButton.disabled = true;
    easyButton.textContent = "바꾸는 중...";
    resultBox.textContent = "잠시만 기다려 주세요.";
    try {
      const response = await fetch("/api/ai-preview", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          book_key: easyButton.dataset.bookKey,
          text,
        }),
      });
      const data = await response.json();
      if (!response.ok) throw new Error(data.message || "AI 생성에 실패했습니다.");
      resultBox.textContent = data.ok ? data.easy_text : data.message;
      if (data.image_url) {
        moodImage.src = data.image_url;
        moodImage.onload = () => {
          aiImageLoading.hidden = true;
          moodImage.hidden = false;
          previewSection.classList.remove("is-making");
          previewSection.classList.add("is-complete");
        };
        imageStatus.textContent = data.cached
          ? "저장된 분위기 이미지를 불러왔습니다."
          : "FLUX가 책 소개를 바탕으로 만든 분위기 이미지입니다.";
      } else {
        aiImageLoading.hidden = true;
        previewSection.classList.remove("is-making");
        imageStatus.textContent = data.image_error || "이미지를 생성하지 못했습니다.";
      }
      if (data.gemini_error) {
        resultBox.textContent = data.gemini_error;
      }
    } catch (error) {
      resultBox.textContent = error.message || "연결에 실패했습니다. API 키와 인터넷 연결을 확인해 주세요.";
      aiImageLoading.hidden = true;
      previewSection.classList.remove("is-making");
      imageStatus.textContent = "이미지를 만들지 못했습니다. 잠시 후 다시 시도해 주세요.";
    } finally {
      easyButton.disabled = false;
      easyButton.textContent = "쉬운 글과 이미지 만들기";
    }
  });
}

const locateButton = document.querySelector("#locateButton");
if (locateButton) {
  const status = document.querySelector("#locationStatus");
  const placeList = document.querySelector("#placeList");
  const map = document.querySelector("#nearbyMap");
  const mapLink = document.querySelector("#largeMapLink");

  const distanceKm = (lat1, lon1, lat2, lon2) => {
    const toRad = (value) => value * Math.PI / 180;
    const dLat = toRad(lat2 - lat1);
    const dLon = toRad(lon2 - lon1);
    const a = Math.sin(dLat / 2) ** 2 +
      Math.cos(toRad(lat1)) * Math.cos(toRad(lat2)) * Math.sin(dLon / 2) ** 2;
    return 6371 * 2 * Math.atan2(Math.sqrt(a), Math.sqrt(1 - a));
  };

  const renderPlaces = (places, latitude, longitude) => {
    placeList.querySelectorAll(".place-card, .place-empty").forEach((item) => item.remove());
    if (!places.length) {
      const empty = document.createElement("div");
      empty.className = "place-empty";
      empty.textContent = "반경 5km 안에서 등록된 도서관이나 서점을 찾지 못했습니다.";
      placeList.appendChild(empty);
      return;
    }
    places.slice(0, 8).forEach((place) => {
      const article = document.createElement("article");
      article.className = "place-card";
      const type = place.tags.amenity === "library" ? "도서관" : "서점";
      const name = place.tags.name || place.tags["name:ko"] || `이름 없는 ${type}`;
      const address = [
        place.tags["addr:city"], place.tags["addr:district"],
        place.tags["addr:street"], place.tags["addr:housenumber"]
      ].filter(Boolean).join(" ") || "지도에서 위치를 확인해 주세요.";
      const distance = distanceKm(latitude, longitude, place.lat, place.lon);
      article.innerHTML =
        `<i class="${type === "서점" ? "pink" : ""}"></i>` +
        `<div><small>${type} · ${distance.toFixed(1)}km</small><b></b><span></span></div>` +
        `<a target="_blank" rel="noopener">지도 ↗</a>`;
      article.querySelector("b").textContent = name;
      article.querySelector("span").textContent = address;
      article.querySelector("a").href =
        `https://www.openstreetmap.org/?mlat=${place.lat}&mlon=${place.lon}#map=17/${place.lat}/${place.lon}`;
      placeList.appendChild(article);
    });
  };

  locateButton.addEventListener("click", () => {
    if (!navigator.geolocation) {
      status.textContent = "이 브라우저에서는 위치 기능을 사용할 수 없습니다.";
      return;
    }
    locateButton.disabled = true;
    locateButton.textContent = "위치 확인 중...";
    status.textContent = "현재 위치를 확인하고 있습니다.";
    navigator.geolocation.getCurrentPosition(async ({ coords }) => {
      const latitude = coords.latitude;
      const longitude = coords.longitude;
      const delta = 0.045;
      map.src = `https://www.openstreetmap.org/export/embed.html?bbox=${longitude-delta}%2C${latitude-delta}%2C${longitude+delta}%2C${latitude+delta}&layer=mapnik&marker=${latitude}%2C${longitude}`;
      mapLink.href = `https://www.openstreetmap.org/?mlat=${latitude}&mlon=${longitude}#map=15/${latitude}/${longitude}`;
      status.textContent = "반경 5km 안의 도서관과 서점을 찾고 있습니다.";
      const query = `[out:json][timeout:20];(nwr(around:5000,${latitude},${longitude})[amenity=library];nwr(around:5000,${latitude},${longitude})[shop=books];);out center tags;`;
      try {
        const response = await fetch(`https://overpass-api.de/api/interpreter?data=${encodeURIComponent(query)}`);
        if (!response.ok) throw new Error();
        const data = await response.json();
        const places = data.elements.map((item) => ({
          ...item,
          lat: item.lat ?? item.center?.lat,
          lon: item.lon ?? item.center?.lon
        })).filter((item) => item.lat && item.lon).sort((a, b) =>
          distanceKm(latitude, longitude, a.lat, a.lon) -
          distanceKm(latitude, longitude, b.lat, b.lon)
        );
        renderPlaces(places, latitude, longitude);
        status.textContent = `현재 위치 주변에서 ${places.length}곳을 찾았습니다.`;
      } catch (error) {
        status.textContent = "장소 검색 서버가 잠시 응답하지 않습니다. 큰 지도에서 주변 장소를 확인해 주세요.";
        renderPlaces([], latitude, longitude);
      } finally {
        locateButton.disabled = false;
        locateButton.textContent = "📍 다시 찾기";
      }
    }, (error) => {
      const messages = {
        1: "위치 권한이 거부되었습니다. 주소창의 위치 권한을 허용해 주세요.",
        2: "현재 위치를 확인할 수 없습니다.",
        3: "위치 확인 시간이 초과되었습니다. 다시 시도해 주세요."
      };
      status.textContent = messages[error.code] || "위치를 확인하지 못했습니다.";
      locateButton.disabled = false;
      locateButton.textContent = "📍 현재 위치로 찾기";
    }, { enableHighAccuracy: true, timeout: 10000, maximumAge: 300000 });
  });
}

const writeToggle = document.querySelector("#writeToggle");
if (writeToggle) {
  writeToggle.addEventListener("click", () => {
    document.querySelector("#postForm").classList.toggle("open");
  });
}

document.querySelectorAll(".comment-toggle").forEach((button) => {
  button.addEventListener("click", () => {
    button.parentElement.querySelector(".community-comments").classList.toggle("open");
  });
});
